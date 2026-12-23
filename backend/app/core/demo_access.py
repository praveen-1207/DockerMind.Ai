"""Cloudflare Access JWT verification for protected demo API requests."""

import asyncio
import json
import time
from typing import Any

import httpx
import jwt
from jwt.algorithms import RSAAlgorithm

from backend.app.core.config import (
    CLOUDFLARE_ACCESS_ENABLED,
    CLOUDFLARE_ACCESS_AUD,
    CLOUDFLARE_ACCESS_TEAM_DOMAIN,
    DEMO_ALLOWED_EMAILS,
)


class InvalidAccessAssertion(Exception):
    """The supplied Access assertion is not authorized."""


class AccessVerificationUnavailable(Exception):
    """The signing keys could not be fetched or validated."""


class CloudflareAccessVerifier:
    def __init__(
        self,
        team_domain: str,
        audience: str,
        allowed_emails: frozenset[str],
        timeout_seconds: float = 5.0,
        cache_seconds: float = 300.0,
    ):
        self.issuer = f"https://{team_domain}"
        self.jwks_url = f"{self.issuer}/cdn-cgi/access/certs"
        self.audience = audience
        self.allowed_emails = frozenset(
            email.strip().casefold() for email in allowed_emails
        )
        self.timeout_seconds = timeout_seconds
        self.cache_seconds = cache_seconds
        self._keys: dict[str, Any] = {}
        self._keys_expire_at = 0.0
        self._keys_lock = asyncio.Lock()

    async def verify(self, token: str) -> dict[str, str]:
        if not token or len(token) > 16_384:
            raise InvalidAccessAssertion("Invalid Access assertion.")

        try:
            header = jwt.get_unverified_header(token)
        except (jwt.PyJWTError, TypeError, ValueError, OverflowError) as exc:
            raise InvalidAccessAssertion("Invalid Access assertion.") from exc

        key_id = header.get("kid")
        if header.get("alg") != "RS256" or not isinstance(key_id, str) or not key_id:
            raise InvalidAccessAssertion("Invalid Access assertion.")

        key = await self._get_signing_key(key_id)
        try:
            claims = jwt.decode(
                token,
                key,
                algorithms=["RS256"],
                audience=self.audience,
                issuer=self.issuer,
                options={"require": ["iss", "aud", "exp"]},
                leeway=0,
            )
        except (jwt.PyJWTError, TypeError, ValueError, OverflowError) as exc:
            raise InvalidAccessAssertion("Invalid Access assertion.") from exc

        audiences = claims.get("aud")
        if isinstance(audiences, str):
            audience_values = {audiences}
        elif isinstance(audiences, list) and all(
            isinstance(value, str) for value in audiences
        ):
            audience_values = set(audiences)
        else:
            raise InvalidAccessAssertion("Invalid Access assertion.")

        if audience_values != {self.audience}:
            raise InvalidAccessAssertion("Invalid Access assertion.")

        email = claims.get("email")
        if not isinstance(email, str):
            raise InvalidAccessAssertion("Invalid Access assertion.")
        normalized_email = email.strip().casefold()
        if normalized_email not in self.allowed_emails:
            raise InvalidAccessAssertion("Invalid Access assertion.")

        return {
            "email": normalized_email,
            "sub": claims.get("sub") if isinstance(claims.get("sub"), str) else "",
        }

    async def _get_signing_key(self, key_id: str) -> Any:
        if self._keys and time.monotonic() < self._keys_expire_at:
            key = self._keys.get(key_id)
            if key is None:
                raise InvalidAccessAssertion("Invalid Access assertion.")
            return key

        async with self._keys_lock:
            if self._keys and time.monotonic() < self._keys_expire_at:
                key = self._keys.get(key_id)
                if key is None:
                    raise InvalidAccessAssertion("Invalid Access assertion.")
                return key

            await self._refresh_signing_keys()
            key = self._keys.get(key_id)
            if key is None:
                raise InvalidAccessAssertion("Invalid Access assertion.")
            return key

    async def _refresh_signing_keys(self) -> None:
        try:
            async with httpx.AsyncClient(
                timeout=self.timeout_seconds,
                follow_redirects=False,
                verify=True,
            ) as client:
                response = await client.get(self.jwks_url)
                response.raise_for_status()
                document = response.json()
        except (httpx.HTTPError, ValueError, TypeError) as exc:
            raise AccessVerificationUnavailable(
                "Cloudflare Access signing keys are unavailable."
            ) from exc

        raw_keys = document.get("keys") if isinstance(document, dict) else None
        if not isinstance(raw_keys, list):
            raise AccessVerificationUnavailable(
                "Cloudflare Access returned invalid signing keys."
            )

        parsed_keys: dict[str, Any] = {}
        for jwk in raw_keys:
            if not isinstance(jwk, dict):
                continue
            if (
                jwk.get("kty") != "RSA"
                or jwk.get("alg") not in (None, "RS256")
                or jwk.get("use") not in (None, "sig")
            ):
                continue
            key_id = jwk.get("kid")
            if not isinstance(key_id, str) or not key_id:
                continue
            try:
                parsed_keys[key_id] = RSAAlgorithm.from_jwk(json.dumps(jwk))
            except (ValueError, TypeError, jwt.PyJWTError):
                continue

        if not parsed_keys:
            raise AccessVerificationUnavailable(
                "Cloudflare Access returned no usable RS256 signing keys."
            )

        self._keys = parsed_keys
        self._keys_expire_at = time.monotonic() + self.cache_seconds


access_verifier = (
    CloudflareAccessVerifier(
        CLOUDFLARE_ACCESS_TEAM_DOMAIN,
        CLOUDFLARE_ACCESS_AUD,
        DEMO_ALLOWED_EMAILS,
    )
    if CLOUDFLARE_ACCESS_ENABLED
    else None
)


async def verify_access_assertion(token: str) -> dict[str, str]:
    if access_verifier is None:
        raise AccessVerificationUnavailable(
            "Cloudflare Access authentication is not configured."
        )
    return await access_verifier.verify(token)

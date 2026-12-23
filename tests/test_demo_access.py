import asyncio
import os
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest.mock import AsyncMock, patch

import httpx
import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from backend.app.core.demo_access import (
    AccessVerificationUnavailable,
    CloudflareAccessVerifier,
    InvalidAccessAssertion,
)
from backend.app.main import app


class CloudflareAccessVerifierTests(unittest.TestCase):
    def setUp(self):
        self.private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )
        self.public_key = self.private_key.public_key()
        self.verifier = CloudflareAccessVerifier(
            team_domain="dockmind.cloudflareaccess.com",
            audience="demo-audience",
            allowed_emails=frozenset({"invited@example.com"}),
        )
        self.verifier._keys = {"test-key": self.public_key}
        self.verifier._keys_expire_at = time.monotonic() + 60

    def make_token(self, **overrides):
        claims = {
            "iss": "https://dockmind.cloudflareaccess.com",
            "aud": ["demo-audience"],
            "exp": int(time.time()) + 60,
            "email": " INVITED@EXAMPLE.COM ",
            "sub": "access-user",
        }
        claims.update(overrides)
        return jwt.encode(
            claims,
            self.private_key,
            algorithm="RS256",
            headers={"kid": "test-key"},
        )

    def test_accepts_rs256_and_normalizes_invited_email(self):
        identity = asyncio.run(self.verifier.verify(self.make_token()))
        self.assertEqual(identity["email"], "invited@example.com")
        self.assertEqual(identity["sub"], "access-user")

    def test_rejects_wrong_audience(self):
        token = self.make_token(aud=["another-audience"])
        with self.assertRaises(InvalidAccessAssertion):
            asyncio.run(self.verifier.verify(token))

    def test_rejects_wrong_issuer(self):
        token = self.make_token(iss="https://other.cloudflareaccess.com")
        with self.assertRaises(InvalidAccessAssertion):
            asyncio.run(self.verifier.verify(token))

    def test_rejects_multiple_audiences(self):
        token = self.make_token(aud=["demo-audience", "another-audience"])
        with self.assertRaises(InvalidAccessAssertion):
            asyncio.run(self.verifier.verify(token))

    def test_rejects_expired_assertion(self):
        token = self.make_token(exp=int(time.time()) - 1)
        with self.assertRaises(InvalidAccessAssertion):
            asyncio.run(self.verifier.verify(token))

    def test_rejects_invalid_signature(self):
        other_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
        )
        token = jwt.encode(
            {
                "iss": "https://dockmind.cloudflareaccess.com",
                "aud": ["demo-audience"],
                "exp": int(time.time()) + 60,
                "email": "invited@example.com",
            },
            other_key,
            algorithm="RS256",
            headers={"kid": "test-key"},
        )
        with self.assertRaises(InvalidAccessAssertion):
            asyncio.run(self.verifier.verify(token))

    def test_rejects_email_not_in_allowlist(self):
        token = self.make_token(email="other@example.com")
        with self.assertRaises(InvalidAccessAssertion):
            asyncio.run(self.verifier.verify(token))

    def test_rejects_non_rs256_algorithm(self):
        token = jwt.encode(
            {
                "iss": "https://dockmind.cloudflareaccess.com",
                "aud": ["demo-audience"],
                "exp": int(time.time()) + 60,
                "email": "invited@example.com",
            },
            "test-only-invalid-algorithm-key-" * 2,
            algorithm="HS256",
            headers={"kid": "test-key"},
        )
        with self.assertRaises(InvalidAccessAssertion):
            asyncio.run(self.verifier.verify(token))

    def test_jwks_fetch_is_https_verified_and_does_not_follow_redirects(self):
        captured = {}
        public_jwk = jwt.algorithms.RSAAlgorithm.to_jwk(
            self.public_key,
            as_dict=True,
        )
        public_jwk.update({"kid": "test-key", "alg": "RS256", "use": "sig"})

        class FakeResponse:
            def raise_for_status(self):
                return None

            def json(self):
                return {"keys": [public_jwk]}

        class FakeAsyncClient:
            def __init__(self, **kwargs):
                captured.update(kwargs)

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc_value, traceback):
                return False

            async def get(self, url):
                captured["url"] = url
                return FakeResponse()

        self.verifier._keys = {}
        with patch("backend.app.core.demo_access.httpx.AsyncClient", FakeAsyncClient):
            asyncio.run(self.verifier._refresh_signing_keys())

        self.assertTrue(captured["url"].startswith("https://"))
        self.assertEqual(captured["timeout"], 5.0)
        self.assertFalse(captured["follow_redirects"])
        self.assertTrue(captured["verify"])
        self.assertIn("test-key", self.verifier._keys)

    def test_jwks_failure_is_not_cached_or_accepted(self):
        class RedirectResponse:
            def raise_for_status(self):
                raise httpx.HTTPStatusError(
                    "redirect refused",
                    request=httpx.Request("GET", "https://example.test"),
                    response=httpx.Response(302),
                )

        class RedirectClient:
            def __init__(self, **kwargs):
                pass

            async def __aenter__(self):
                return self

            async def __aexit__(self, exc_type, exc_value, traceback):
                return False

            async def get(self, url):
                self.url = url
                return RedirectResponse()

        self.verifier._keys = {}
        with patch(
            "backend.app.core.demo_access.httpx.AsyncClient",
            RedirectClient,
        ):
            with self.assertRaises(AccessVerificationUnavailable):
                asyncio.run(self.verifier.verify(self.make_token()))
        self.assertEqual(self.verifier._keys, {})

    def test_cached_signing_key_avoids_repeated_jwks_fetch(self):
        with patch.object(
            self.verifier,
            "_refresh_signing_keys",
            new_callable=AsyncMock,
        ) as refresh:
            key = asyncio.run(self.verifier._get_signing_key("test-key"))
        self.assertIs(key, self.public_key)
        refresh.assert_not_awaited()

    def test_explicit_cloudflare_rejects_incomplete_configuration(self):
        project_root = Path(__file__).resolve().parents[1]
        env = os.environ.copy()
        env["DEMO_MODE"] = "true"
        env["CLOUDFLARE_ACCESS_ENABLED"] = "true"
        env.pop("CLOUDFLARE_ACCESS_TEAM_DOMAIN", None)
        env.pop("CLOUDFLARE_ACCESS_AUD", None)
        env.pop("DEMO_ALLOWED_EMAILS", None)

        result = subprocess.run(
            [sys.executable, "-c", "import backend.app.core.config"],
            cwd=project_root,
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("CLOUDFLARE_ACCESS_TEAM_DOMAIN", result.stderr)

    def test_production_starts_locked_without_access_configuration(self):
        project_root = Path(__file__).resolve().parents[1]
        env = os.environ.copy()
        env["NODE_ENV"] = "production"
        env["CLOUDFLARE_ACCESS_ENABLED"] = "false"
        env.pop("DOCKMIND_ACCESS_HASHES", None)
        env["DEMO_MODE"] = "false"
        env.pop("CLOUDFLARE_ACCESS_TEAM_DOMAIN", None)
        env.pop("CLOUDFLARE_ACCESS_AUD", None)
        env.pop("DEMO_ALLOWED_EMAILS", None)

        result = subprocess.run(
            [sys.executable, "-c", "import backend.app.core.config"],
            cwd=project_root,
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class DemoAccessMiddlewareTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app, base_url="http://127.0.0.1")

    def test_demo_api_rejects_missing_assertion(self):
        with patch("backend.app.main.CLOUDFLARE_ACCESS_ENABLED", True):
            response = self.client.get("/api/not-a-route")
        self.assertEqual(response.status_code, 401)

    def test_demo_api_protects_health_route(self):
        with patch("backend.app.main.CLOUDFLARE_ACCESS_ENABLED", True):
            response = self.client.get("/api/health")
        self.assertEqual(response.status_code, 401)

    def test_demo_api_verifies_assertion_before_route_handling(self):
        with (
            patch("backend.app.main.CLOUDFLARE_ACCESS_ENABLED", True),
            patch(
                "backend.app.main.verify_access_assertion",
                new_callable=AsyncMock,
            ) as verify,
        ):
            response = self.client.get(
                "/api/not-a-route",
                headers={"cf-access-jwt-assertion": "opaque-test-token"},
            )
        self.assertEqual(response.status_code, 404)
        verify.assert_awaited_once_with("opaque-test-token")

    def test_local_api_does_not_require_or_verify_assertion(self):
        with (
            patch("backend.app.main.CLOUDFLARE_ACCESS_ENABLED", False),
            patch(
                "backend.app.main.verify_access_assertion",
                new_callable=AsyncMock,
            ) as verify,
        ):
            response = self.client.get("/api/not-a-route")
        self.assertEqual(response.status_code, 404)
        verify.assert_not_awaited()

    def test_demo_api_fails_closed_when_jwks_is_unavailable(self):
        with (
            patch("backend.app.main.CLOUDFLARE_ACCESS_ENABLED", True),
            patch(
                "backend.app.main.verify_access_assertion",
                new_callable=AsyncMock,
                side_effect=AccessVerificationUnavailable(),
            ),
        ):
            response = self.client.get(
                "/api/not-a-route",
                headers={"cf-access-jwt-assertion": "opaque-test-token"},
            )
        self.assertEqual(response.status_code, 503)


if __name__ == "__main__":
    unittest.main()

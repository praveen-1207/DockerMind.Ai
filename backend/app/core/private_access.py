"""Private GitHub is explicit, single-process, and disabled on shared staging."""
import os
from contextvars import ContextVar
from pathlib import Path
from typing import Annotated

from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from cryptography.hazmat.primitives.serialization import load_pem_private_key
from pydantic import BaseModel, ConfigDict, Field, PositiveInt, SecretStr

from backend.app.core.config import CLOUDFLARE_ACCESS_ENABLED, DEMO_ALLOWED_EMAILS, DEMO_MODE, WORKSPACE_BASE_DIR


email = ContextVar("verified_email", default="")
subject = ContextVar("verified_subject", default="")
Name = Annotated[str, Field(pattern=r"^[A-Za-z0-9_-][A-Za-z0-9_.-]{0,99}$")]


class Grant(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)
    email: str
    github_user_id: PositiveInt
    installation_id: PositiveInt
    organization_id: PositiveInt
    owner: Name
    repository_id: PositiveInt
    repository: Name


class AppSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    app_id: PositiveInt
    client_id: str = Field(pattern=r"^[a-zA-Z0-9_-]+$")
    client_secret: SecretStr
    private_key: SecretStr
    origin: str = Field(pattern=r"^https://[a-z0-9.-]+$")
    grants: list[Grant] = Field(min_length=1, max_length=500)

    @property
    def callback(self) -> str:
        return self.origin + "/api/github/callback"


def load_settings() -> AppSettings | None:
    value = os.environ.get("DOCKMIND_GITHUB_APP_FILE")
    if not value:
        return None
    if not CLOUDFLARE_ACCESS_ENABLED or not DEMO_MODE or os.getenv("RENDER", "").strip().lower() in {"true", "1", "yes", "on"}:
        raise RuntimeError("Private imports require an authenticated dedicated host.")
    try:
        file = Path(value)
        root = Path(__file__).resolve().parents[3]
        if (not file.is_absolute() or file.is_symlink() or not file.is_file()
                or file.resolve().is_relative_to(root)
                or file.resolve().is_relative_to(WORKSPACE_BASE_DIR.resolve())
                or (os.name == "posix" and (file.stat().st_mode & 0o077 or file.stat().st_uid not in {0, os.getuid()}))):
            raise ValueError()
        settings = AppSettings.model_validate_json(file.read_bytes())
        if not settings.private_key.get_secret_value() or not settings.client_secret.get_secret_value():
            raise ValueError()
        key = load_pem_private_key(settings.private_key.get_secret_value().encode(), password=None)
        if not isinstance(key, RSAPrivateKey) or key.key_size < 2048:
            raise ValueError()
        keys = {(g.email, g.repository_id) for g in settings.grants}
        if len(keys) != len(settings.grants) or any(g.email not in DEMO_ALLOWED_EMAILS for g in settings.grants):
            raise ValueError()
        return settings
    except Exception:
        # Pydantic diagnostics may contain the raw input, including the signing key.
        raise RuntimeError("Invalid or insecure private GitHub configuration.") from None


settings = load_settings()


def allowed() -> list[Grant]:
    if not settings or not email.get() or not subject.get():
        return []
    return [grant for grant in settings.grants if grant.email == email.get()]

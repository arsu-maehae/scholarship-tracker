"""Deployment settings, read from the environment (docs/DEPLOY.md).

No error here may quote a connection string or any part of it: these messages
reach host logs, and the logs of the scheduled workflow are public.
"""
from urllib.parse import urlsplit

from sqlalchemy import URL
from sqlalchemy.engine import make_url
from sqlalchemy.pool import NullPool

MODES = ("local", "public")
LOOPBACK = ("127.0.0.1", "localhost", "::1")
SECURE_SSL = ("require", "verify-ca", "verify-full")


class SettingsError(RuntimeError):
    """A setting the owner must correct."""


def app_mode(env):
    """APP_MODE: 'local' when unset. Anything unexpected stops the program, so a
    typo on a host can never mount the personal tracker."""
    mode = env.get("APP_MODE", "local")
    if mode not in MODES:
        raise SettingsError("APP_MODE must be 'local' or 'public'")
    return mode


def database_url(env):
    """DATABASE_URL if set, otherwise (local mode only) the POSTGRES_* settings."""
    mode = app_mode(env)
    raw = env.get("DATABASE_URL", "").strip()
    if not raw:
        if mode == "public":
            raise SettingsError("DATABASE_URL is required when APP_MODE is 'public'")
        return URL.create(
            drivername="postgresql+psycopg",
            username=env["POSTGRES_USER"],
            password=env["POSTGRES_PASSWORD"],
            host=env.get("POSTGRES_HOST", "127.0.0.1"),
            port=int(env.get("POSTGRES_PORT", "5433")),
            database=env["POSTGRES_DB"],
        )
    invalid = ("DATABASE_URL is not a valid PostgreSQL address. It must start with postgresql:// "
               "and name a host and a database (copy only the address, without 'psql' or quotes)")
    try:
        url = make_url(raw)
    except Exception:
        # The library's own message repeats the whole string.
        raise SettingsError(invalid) from None
    if url.drivername not in ("postgres", "postgresql", "postgresql+psycopg") or not url.host or not url.database:
        raise SettingsError(invalid)
    url = url.set(drivername="postgresql+psycopg")
    if mode == "public":
        sslmode = url.query.get("sslmode")
        if sslmode is None:
            return url.update_query_dict({"sslmode": "require"})
        if sslmode not in SECURE_SSL:
            raise SettingsError("In public mode DATABASE_URL needs sslmode=require or stronger")
    elif url.host not in LOOPBACK or "host" in url.query or "hostaddr" in url.query:
        # Local mode mounts the tracker, whose personal data must stay on this computer.
        raise SettingsError("In local mode DATABASE_URL must point to this computer. "
                            "A hosted database needs APP_MODE=public")
    return url


def engine_options(env):
    """How to connect. A hosted database that has gone to sleep needs longer to answer."""
    connect = {"connect_timeout": 15 if app_mode(env) == "public" else 5}
    if env.get("VERCEL"):
        # Function instances come and go, so Neon's pooled address (a "-pooler" host)
        # keeps the connections. Prepared statements are left off behind that pooler.
        return {"poolclass": NullPool, "connect_args": connect | {"prepare_threshold": None}}
    return {"pool_pre_ping": True, "connect_args": connect}


def frontend_origin(env):
    """The one web origin allowed to call the public API."""
    value = env.get("FRONTEND_ORIGIN", "").strip().removesuffix("/")
    invalid = ("FRONTEND_ORIGIN must be one origin such as https://example.vercel.app "
               "(no path, no wildcard)")
    try:
        parts = urlsplit(value)
        parts.port  # reject a malformed port
    except ValueError:
        raise SettingsError(invalid) from None
    secure = parts.scheme == "https" or (parts.scheme == "http" and parts.hostname in LOOPBACK)
    if (not secure or not parts.hostname or "*" in value or "@" in parts.netloc
            or value != f"{parts.scheme}://{parts.netloc}" or value != value.lower()
            or any(c.isspace() or c == "," for c in value)):
        raise SettingsError(invalid)
    return value

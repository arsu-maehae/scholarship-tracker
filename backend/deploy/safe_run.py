"""Run one backend command against a hosted database without showing its address.

  python -m deploy.safe_run <module> [arguments]      with DATABASE_URL set

The scheduled workflow's logs are public, and a database error names the host,
the user and more. So every part of DATABASE_URL is removed from the output, and
error output is withheld except the command's own messages and the error type.
The command always runs in public mode, so SSL is required.
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import threading
from urllib.parse import unquote, urlsplit

from sqlalchemy.engine import make_url

BACKEND = Path(__file__).resolve().parent.parent
HIDDEN = "[hidden]"
# At least one character after the scheme, so advice naming "postgresql://" stays readable.
ADDRESS = re.compile(r"postgres(?:ql)?(?:\+\w+)?://[^\s'\"]+", re.IGNORECASE)
IPV4 = re.compile(r"(?<![\d.])(?:\d{1,3}\.){3}\d{1,3}(?![\d.])")
IPV6 = re.compile(r"(?<![\w:.])(?:[0-9a-f]{0,4}:){2,7}[0-9a-f]{0,4}(?![\w:])", re.IGNORECASE)
# Words of a connection string that are not secret and appear in ordinary output.
ORDINARY = {"postgres", "postgresql", "psycopg", "psql", "sslmode", "require", "verify", "full",
            "channel_binding", "5432"}
# Lines of error output that may be shown (scrubbed): messages the commands write themselves.
SHOWN = ("ERROR: ", "INFO  [alembic", "FAILED: ", "settings.SettingsError: ")
EXCEPTION = re.compile(r"^((?:\w+\.)*\w*(?:Error|Exception))\b")
DRIVER_ERROR = re.compile(r"\((psycopg\.[\w.]+)\)")


def secret_parts(raw):
    """Every piece of the address that must not appear, longest first."""
    raw = raw.strip()
    parts = {raw}
    try:
        url = make_url(raw)
        parts |= {url.username, url.password, url.host, url.database}
        parts |= {value for key, value in url.query.items() if key in ("host", "hostaddr", "user", "password")
                  and isinstance(value, str)}
    except Exception:
        pass
    try:
        split = urlsplit(raw)
        parts |= {split.netloc, split.username, split.password, split.hostname}
    except ValueError:
        pass
    # A badly written address (a password with @ in it, say) splits differently
    # in each library, so every piece between separators counts as well.
    parts |= set(re.split(r"[\s/:@?&=#'\"]+", raw))
    parts |= {unquote(part) for part in parts if part}
    # The first label of a host name identifies the database server on its own.
    parts |= {part.split(".")[0] for part in parts if part and "." in part and not IPV4.fullmatch(part)}
    return sorted((part for part in parts if part and len(part) >= 3 and part.lower() not in ORDINARY),
                  key=len, reverse=True)


def scrub(line, secrets):
    line = ADDRESS.sub(HIDDEN, line)
    for secret in secrets:
        line = re.sub(re.escape(secret), HIDDEN, line, flags=re.IGNORECASE)
    return line


def safe_errors(lines, secrets):
    """What may be shown of the error output."""
    shown, kinds, hidden = [], [], 0
    for line in lines:
        line = line.rstrip("\r\n")
        if line.startswith(SHOWN):
            # Database errors also name the server's network address.
            shown.append(IPV6.sub(HIDDEN, IPV4.sub(HIDDEN, scrub(line, secrets))))
            continue
        hidden += bool(line.strip())
        found = EXCEPTION.match(line)
        for kind in ([found.group(1)] if found else []) + DRIVER_ERROR.findall(line):
            kind = scrub(kind, secrets)
            if kind not in kinds:
                kinds.append(kind)
    if hidden:
        shown.append(f"Error details withheld ({hidden} lines), because they can name the database.")
    if kinds:
        shown.append("Error types: " + ", ".join(kinds))
    return shown


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    # Thai text in a record must not crash an older Windows console.
    sys.stdout.reconfigure(errors="replace")
    sys.stderr.reconfigure(errors="replace")
    if not argv:
        print("ERROR: Name the module to run, for example: python -m deploy.safe_run pipeline.report", file=sys.stderr)
        return 2
    raw = os.environ.get("DATABASE_URL", "").strip()
    if not raw:
        # Never fall back to the local database settings.
        print("ERROR: DATABASE_URL is not set (in GitHub Actions: the DATABASE_URL_WRITER secret).", file=sys.stderr)
        return 2
    secrets = secret_parts(raw)
    env = os.environ | {"APP_MODE": "public", "DATABASE_URL": raw,
                        "PYTHONUNBUFFERED": "1", "PYTHONIOENCODING": "utf-8"}
    child = subprocess.Popen([sys.executable, "-m", *argv], cwd=BACKEND, env=env, stdout=subprocess.PIPE,
                             stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    errors = []
    reader = threading.Thread(target=lambda: errors.extend(child.stderr), daemon=True)
    reader.start()
    for line in child.stdout:
        print(scrub(line.rstrip("\r\n"), secrets), flush=True)
    code = child.wait()
    reader.join()
    for line in safe_errors(errors, secrets):
        print(line, file=sys.stderr, flush=True)
    return code


if __name__ == "__main__":
    raise SystemExit(main())

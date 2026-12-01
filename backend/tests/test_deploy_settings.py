"""Offline tests for the deployment settings and the two application modes.

No database is contacted. Run from backend:
python -m unittest discover -s tests -p "test_deploy*.py" -v
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest

from sqlalchemy.pool import NullPool

from settings import SettingsError, app_mode, database_url, engine_options, frontend_origin

BACKEND = Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent
LOCAL = {"POSTGRES_USER": "u", "POSTGRES_PASSWORD": "p", "POSTGRES_DB": "d"}
SECRET = "s3cretpass_zz"
HOSTED = f"postgresql://secretuser_zz:{SECRET}@secret-host-zz.invalid/secretdb_zz"
ORIGIN = "https://catalogue.example.org"


class SettingsTests(unittest.TestCase):
    def test_mode(self):
        self.assertEqual(app_mode({}), "local")
        self.assertEqual(app_mode({"APP_MODE": "public"}), "public")
        for value in ("", "Public", "PUBLIC", "prod", " public"):
            with self.subTest(value=value), self.assertRaises(SettingsError):
                app_mode({"APP_MODE": value})

    def test_local_settings_still_work(self):
        url = database_url(LOCAL)
        self.assertEqual((url.drivername, url.host, url.port, url.database, url.password),
                         ("postgresql+psycopg", "127.0.0.1", 5433, "d", "p"))
        self.assertNotIn("sslmode", url.query)
        url = database_url({"DATABASE_URL": "postgresql://u:p@localhost:5433/d"})
        self.assertEqual((url.drivername, url.host), ("postgresql+psycopg", "localhost"))

    def test_public_mode_requires_a_url_and_ssl(self):
        public = {"APP_MODE": "public"}
        with self.assertRaisesRegex(SettingsError, "DATABASE_URL is required"):
            database_url(LOCAL | public)
        for prefix in ("postgres://", "postgresql://", "postgresql+psycopg://"):
            url = database_url(public | {"DATABASE_URL": HOSTED.replace("postgresql://", prefix)})
            self.assertEqual((url.drivername, url.query["sslmode"]), ("postgresql+psycopg", "require"))
        kept = database_url(public | {"DATABASE_URL": HOSTED + "?sslmode=verify-full&channel_binding=require"})
        self.assertEqual(dict(kept.query), {"sslmode": "verify-full", "channel_binding": "require"})
        for query in ("?sslmode=disable", "?sslmode=allow", "?sslmode=prefer", "?sslmode=require&sslmode=disable"):
            with self.subTest(query=query), self.assertRaisesRegex(SettingsError, "sslmode"):
                database_url(public | {"DATABASE_URL": HOSTED + query})

    def test_local_mode_refuses_a_database_elsewhere(self):
        for url in (HOSTED, "postgresql://u:p@127.0.0.1/d?host=secret-host-zz.invalid",
                    "postgresql://u:p@127.0.0.1/d?hostaddr=93.184.216.34"):
            with self.subTest(url=url), self.assertRaisesRegex(SettingsError, "this computer"):
                database_url({"DATABASE_URL": url})

    def test_bad_urls_are_not_quoted_back(self):
        for raw in (f"psql '{HOSTED}'", f"mysql://secretuser_zz:{SECRET}@secret-host-zz.invalid/d",
                    f"postgresql://secretuser_zz:{SECRET}@secret-host-zz.invalid:port/d",
                    f"postgresql://secretuser_zz:{SECRET}@secret-host-zz.invalid", SECRET):
            for mode in ("local", "public"):
                with self.subTest(raw=raw, mode=mode), self.assertRaises(SettingsError) as caught:
                    database_url({"APP_MODE": mode, "DATABASE_URL": raw})
                message = str(caught.exception)
                for secret in (SECRET, "secretuser_zz", "secret-host-zz"):
                    self.assertNotIn(secret, message)
                self.assertIsNone(caught.exception.__cause__)

    def test_connection_options(self):
        self.assertEqual(engine_options({}), {"pool_pre_ping": True, "connect_args": {"connect_timeout": 5}})
        self.assertEqual(engine_options({"APP_MODE": "public"}),
                         {"pool_pre_ping": True, "connect_args": {"connect_timeout": 15}})
        # On Vercel the database's pooler keeps the connections.
        self.assertEqual(engine_options({"APP_MODE": "public", "VERCEL": "1"}),
                         {"poolclass": NullPool, "connect_args": {"connect_timeout": 15, "prepare_threshold": None}})

    def test_frontend_origin(self):
        for value, expected in ((ORIGIN, ORIGIN), (ORIGIN + "/", ORIGIN),
                                ("http://127.0.0.1:4173", "http://127.0.0.1:4173")):
            self.assertEqual(frontend_origin({"FRONTEND_ORIGIN": value}), expected)
        for value in ("", "*", "https://*.example.org", "http://catalogue.example.org", ORIGIN + "/app",
                      ORIGIN + "?a=1", f"{ORIGIN},{ORIGIN}", "catalogue.example.org", "https://u@example.org",
                      "https://Catalogue.example.org", "https://example.org:x", "null"):
            with self.subTest(value=value), self.assertRaises(SettingsError):
                frontend_origin({"FRONTEND_ORIGIN": value})


# Run in a fresh interpreter, as a host starts it, with only the settings given.
INSPECT = """
import json, sys
from fastapi.testclient import TestClient
import main
client = TestClient(main.app, base_url="http://127.0.0.1:8000", client=("127.0.0.1", 50000))
def head(origin, method="GET", path="/health"):
    headers = {"Origin": origin}
    if method == "OPTIONS":
        headers["Access-Control-Request-Method"] = sys.argv[1]
    answer = client.request(method, path, headers=headers)
    return [answer.status_code, answer.headers.get("access-control-allow-origin"),
            answer.headers.get("access-control-allow-methods")]
print(json.dumps({
    "paths": sorted(client.get("/openapi.json").json()["paths"]),
    "tracker_imported": "tracker" in sys.modules,
    "applications": client.post("/api/applications", json={}).status_code,
    "applications_get": client.get("/api/applications/1/tasks").status_code,
    "allowed": head("https://catalogue.example.org"),
    "other": head("https://elsewhere.example.org"),
    "preflight": head("https://catalogue.example.org", "OPTIONS", "/api/scholarships"),
}))
"""


def start(settings, method="GET", code=INSPECT):
    # Only what Python needs to start, plus the settings under test. Set variables
    # win over the root .env file, so every one that matters is given here.
    env = {key: value for key, value in os.environ.items()
           if key.upper() in ("PATH", "SYSTEMROOT", "TEMP", "TMP", "HOME", "USERPROFILE")}
    env |= {"DATABASE_URL": "", "FRONTEND_ORIGIN": "", "APP_MODE": "local"} | LOCAL | settings
    return subprocess.run([sys.executable, "-c", code, method], cwd=BACKEND, env=env,
                          capture_output=True, text=True, timeout=120)


PUBLIC = {"APP_MODE": "public", "FRONTEND_ORIGIN": ORIGIN, "DATABASE_URL": HOSTED}
TRACKER = "/api/applications"


class ApplicationModeTests(unittest.TestCase):
    def inspect(self, settings, method="GET"):
        result = start(settings, method)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_public_mode_has_no_tracker_and_one_cors_origin(self):
        seen = self.inspect(PUBLIC)
        self.assertEqual([path for path in seen["paths"] if path.startswith(TRACKER)], [])
        self.assertIn("/api/scholarships", seen["paths"])
        self.assertIn("/health/db", seen["paths"])
        self.assertFalse(seen["tracker_imported"])
        self.assertEqual((seen["applications"], seen["applications_get"]), (404, 404))
        self.assertEqual(seen["allowed"][:2], [200, ORIGIN])
        self.assertEqual(seen["other"][:2], [200, None])
        self.assertEqual(seen["preflight"], [200, ORIGIN, "GET"])
        for method in ("POST", "PUT", "DELETE"):
            with self.subTest(method=method):
                self.assertEqual(self.inspect(PUBLIC, method)["preflight"][0], 400)

    def test_local_mode_is_unchanged(self):
        seen = self.inspect({})
        self.assertIn(TRACKER, seen["paths"])
        self.assertTrue(seen["tracker_imported"])
        self.assertEqual(seen["allowed"][:2], [200, None])

    def test_vercel_uses_no_local_pool_and_cannot_mount_the_tracker_remotely(self):
        code = "import database, main; print(type(database.engine.pool).__name__)"
        for settings, pool in ((PUBLIC | {"VERCEL": "1"}, "NullPool"), (PUBLIC, "QueuePool")):
            result = start(settings, code=code)
            self.assertEqual((result.returncode, result.stdout.strip()), (0, pool), result.stderr)
        # A forgotten APP_MODE on a host stops startup instead of serving the tracker.
        forgotten = start({"VERCEL": "1", "DATABASE_URL": HOSTED}, code="import main")
        self.assertNotEqual(forgotten.returncode, 0)
        self.assertIn("this computer", forgotten.stderr)

    def test_wrong_settings_stop_startup_without_showing_the_address(self):
        for settings in (PUBLIC | {"APP_MODE": "pubic"}, PUBLIC | {"APP_MODE": ""},
                         PUBLIC | {"FRONTEND_ORIGIN": "*"}, PUBLIC | {"FRONTEND_ORIGIN": ""},
                         PUBLIC | {"DATABASE_URL": f"psql '{HOSTED}'"}, {"DATABASE_URL": HOSTED}):
            with self.subTest(settings=settings):
                result = start(settings, code="import main")
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("SettingsError", result.stderr)
                for secret in (SECRET, "secretuser_zz", "secret-host-zz", "secretdb_zz"):
                    self.assertNotIn(secret, result.stdout + result.stderr)


class VercelFileTests(unittest.TestCase):
    def read(self, path):
        return json.loads((ROOT / path).read_text(encoding="utf-8"))

    def test_only_main_is_deployed(self):
        # "**" rather than "*": branch names here contain a slash.
        for path in ("backend/vercel.json", "frontend/vercel.json"):
            self.assertEqual(self.read(path)["git"]["deploymentEnabled"], {"**": False, "main": True}, path)

    def test_api_runs_beside_the_database_without_its_tests(self):
        config = self.read("backend/vercel.json")
        self.assertEqual(config["regions"], ["sin1"])
        self.assertEqual(config["functions"], {"main.py": {"excludeFiles": "tests/**"}})

    def test_ci_covers_the_hosted_python_version(self):
        version = (BACKEND / ".python-version").read_text(encoding="utf-8").strip()
        workflow = (ROOT / ".github" / "workflows" / "checks.yml").read_text(encoding="utf-8")
        self.assertIn(f"'{version}'", workflow)


if __name__ == "__main__":
    unittest.main()

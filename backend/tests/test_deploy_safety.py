"""The connection string, host, user and password never reach the output.

The workflow's logs are public. These tests run the real commands against
addresses that cannot work, with distinctive made-up secrets. No server is needed.

Run from backend: python -m unittest discover -s tests -p "test_deploy*.py" -v
"""
import os
from pathlib import Path
import re
import subprocess
import sys
import unittest

from deploy.safe_run import safe_errors, scrub, secret_parts
from settings import SettingsError, database_url

BACKEND = Path(__file__).resolve().parent.parent
ROOT = BACKEND.parent
USER, PASSWORD, DATABASE = "secretuser_zz", "s3cretpass_zz", "secretdb_zz"
HOST = "ep-secretlabel-zz.secretdomain-zz.invalid"
SECRETS = (USER, PASSWORD, DATABASE, HOST, "ep-secretlabel-zz", "secretdomain")
WORKS_NOWHERE = f"postgresql://{USER}:{PASSWORD}@{HOST}/{DATABASE}"
# Every command the workflow and the owner's script run.
COMMANDS = (("alembic", "current"), ("alembic", "upgrade", "head"), ("pipeline.run",), ("pipeline.report",),
            ("pipeline.sources", "sync"), ("deploy.load_catalogue",))


def command(arguments, url, wrapped=True):
    env = os.environ | {"DATABASE_URL": url, "APP_MODE": "public"}
    prefix = [sys.executable, "-m"] + (["deploy.safe_run"] if wrapped else [])
    result = subprocess.run([*prefix, *arguments], cwd=BACKEND, env=env, capture_output=True,
                            text=True, errors="replace", timeout=180)
    return result.returncode, result.stdout + result.stderr


class WrappedCommandTests(unittest.TestCase):
    def check(self, arguments, url, secrets):
        code, output = command(arguments, url)
        self.assertNotEqual(code, 0, output)
        for secret in secrets:
            self.assertNotIn(secret.lower(), output.lower())
        # The bare scheme may appear in advice; nothing may follow it.
        self.assertNotRegex(output, r"postgres(ql)?(\+\w+)?://[^\s'\"]")
        self.assertNotIn("Traceback", output)
        return output

    def test_without_the_wrapper_a_database_error_names_the_host(self):
        # The reason the wrapper exists, and proof that these tests can fail.
        code, output = command(("alembic", "current"), WORKS_NOWHERE, wrapped=False)
        self.assertNotEqual(code, 0)
        self.assertIn(HOST, output)

    def test_every_command_with_an_unknown_host(self):
        for arguments in COMMANDS:
            with self.subTest(arguments=arguments):
                output = self.check(arguments, WORKS_NOWHERE, SECRETS)
                self.assertRegex(output, r"ERROR: |Error types: ")

    def test_a_server_that_refuses_the_connection(self):
        url = f"postgresql://{USER}:{PASSWORD}@127.0.0.1:1/{DATABASE}"
        for arguments in (("alembic", "upgrade", "head"), ("pipeline.report",)):
            with self.subTest(arguments=arguments):
                self.check(arguments, url, (USER, PASSWORD, DATABASE, "127.0.0.1"))

    def test_badly_written_addresses(self):
        for url in (f"psql '{WORKS_NOWHERE}'", f'"{WORKS_NOWHERE}"', PASSWORD,
                    f"mysql://{USER}:{PASSWORD}@{HOST}/{DATABASE}",
                    f"postgresql://{USER}:{PASSWORD}@{HOST}:notaport/{DATABASE}",
                    # An unencoded @ moves part of the password into the host name.
                    f"postgresql://{USER}:first-zz@{PASSWORD}@{HOST}/{DATABASE}",
                    f"{WORKS_NOWHERE}?sslmode=disable"):
            for arguments in (("alembic", "current"), ("pipeline.run",)):
                with self.subTest(url=url, arguments=arguments):
                    self.check(arguments, url, SECRETS + ("first-zz",))

    def test_without_an_address_nothing_runs(self):
        code, output = command(("pipeline.run",), "")
        self.assertEqual(code, 2)
        self.assertIn("DATABASE_URL is not set", output)


class FilterTests(unittest.TestCase):
    secrets = secret_parts(WORKS_NOWHERE)

    def test_ordinary_output_is_untouched_and_secrets_are_removed(self):
        ordinary = "[1/20] UNCHANGED: source 3 daad:stem-masters:2027-2028 [primary] https://example.org/full?x=require"
        self.assertEqual(scrub(ordinary, self.secrets), ordinary)
        line = scrub(f"user {USER.upper()} at {HOST} ({WORKS_NOWHERE}) pw {PASSWORD} ep-secretlabel-zz", self.secrets)
        for secret in SECRETS:
            self.assertNotIn(secret.lower(), line.lower())
        encoded = secret_parts("postgresql://owner:p%40ss-word@db.example.invalid/app")
        self.assertNotIn("p@ss-word", scrub("password p@ss-word", encoded))

    def test_the_advice_about_a_bad_address_stays_readable(self):
        with self.assertRaises(SettingsError) as caught:
            database_url({"APP_MODE": "public", "DATABASE_URL": "not an address"})
        line = f"settings.SettingsError: {caught.exception}"
        self.assertIn("start with postgresql:// and", line)
        self.assertEqual(safe_errors([line + "\n"], self.secrets), [line])
        # Anything after the scheme is still removed, however short.
        for address in ("postgresql://x", "POSTGRES://u@h", "postgresql+psycopg://h/d"):
            self.assertEqual(scrub(f"see {address} now", []), "see [hidden] now")

    def test_error_output_is_withheld_except_the_commands_own_messages(self):
        lines = [
            "INFO  [alembic.runtime.migration] Running upgrade a -> b, add a column\n",
            "Traceback (most recent call last):\n",
            f'  File "x.py", line 1, in <module>\n',
            f'sqlalchemy.exc.OperationalError: (psycopg.OperationalError) connection to server at "{HOST}" '
            f'(203.0.113.7), port 5432 failed: FATAL: password authentication failed for user "{USER}"\n',
            "DETAIL: something at 203.0.113.7\n",
            f"ERROR: could not reach {HOST} (203.0.113.7, 2001:db8::7)\n",
        ]
        shown = safe_errors(lines, self.secrets)
        self.assertEqual(shown[:2], ["INFO  [alembic.runtime.migration] Running upgrade a -> b, add a column",
                                     "ERROR: could not reach [hidden] ([hidden], [hidden])"])
        self.assertEqual(shown[2:], ["Error details withheld (4 lines), because they can name the database.",
                                     "Error types: sqlalchemy.exc.OperationalError, psycopg.OperationalError"])


class StaticTests(unittest.TestCase):
    def test_workflow_gives_the_secret_only_to_wrapped_commands(self):
        workflow = (ROOT / ".github" / "workflows" / "page-checks.yml").read_text(encoding="utf-8")
        lines = [line.strip() for line in workflow.splitlines() if not line.strip().startswith("#")]
        self.assertEqual({line for line in lines if "secrets" in line},
                         {"DATABASE_URL: ${{ secrets.DATABASE_URL_WRITER }}"})
        for line in lines:
            if "python " in line and "pip install" not in line and not line.startswith("python-version"):
                self.assertIn("python -m deploy.safe_run pipeline.", line)
        for forbidden in ("$DATABASE_URL", "${DATABASE_URL", "set -x", "printenv", "toJSON", "extraction",
                          "import_catalogue", "load_catalogue", "pull_request"):
            self.assertNotIn(forbidden, workflow)
        self.assertIn("workflow_dispatch:", lines)

    def test_script_runs_database_commands_only_through_the_wrapper(self):
        script = (ROOT / "scripts" / "online_catalogue.ps1").read_text(encoding="utf-8")
        calls = [line.strip() for line in script.splitlines() if "& $python" in line]
        self.assertEqual(calls, ["& $python -m deploy.safe_run @Arguments"])
        self.assertIn("-AsSecureString", script)
        self.assertIn("Remove-Item Env:DATABASE_URL", script)
        # The address is never printed or put into a message.
        for line in script.splitlines():
            if re.search(r"Write-|throw|Read-Host", line):
                self.assertNotRegex(line, r"DATABASE_URL|\$secure\b.*\.Password")


if __name__ == "__main__":
    unittest.main()

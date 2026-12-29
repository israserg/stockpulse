"""Run all tests against a throwaway Odoo built from this folder, then remove it. Extra arguments go to pytest."""
import os
import pathlib
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
PORT = os.environ.get("STOCKPULSE_TEST_PORT", "8071")
COMPOSE = ["docker", "compose", "-p", "stockpulse-test"]
env = {**os.environ, "STOCKPULSE_PORT": PORT, "BASE_URL": f"http://127.0.0.1:{PORT}"}


def run(*cmd, **kw):
    return subprocess.run(cmd, cwd=ROOT, env=env, **kw).returncode


try:
    run(*COMPOSE, "down", "-v", capture_output=True)
    if run(*COMPOSE, "up", "-d", "--build", "--wait", "--wait-timeout", "300", capture_output=True) != 0:
        run(*COMPOSE, "logs", "--tail", "40", "odoo")
        sys.exit("Odoo did not start with this code")
    sys.exit(run(sys.executable, "-m", "pytest", *sys.argv[1:]))
finally:
    run(*COMPOSE, "down", "-v", capture_output=True)

"""Run inside dbus-run-session with a temporary CI-only keyring."""
import os
from pathlib import Path
import secrets
import subprocess
import sys
import tempfile

with tempfile.TemporaryDirectory(prefix='shared-login-keyring-') as folder:
    runtime = Path(folder) / 'runtime'
    runtime.mkdir(mode=0o700)
    env = dict(os.environ, XDG_DATA_HOME=str(Path(folder) / 'data'), XDG_RUNTIME_DIR=str(runtime),
               GNOME_KEYRING_CONTROL=str(runtime / 'keyring'))
    # This password protects only a fresh, disposable test keyring.
    subprocess.run(['gnome-keyring-daemon', '--unlock', '--components=secrets'],
                   input=secrets.token_urlsafe(32) + '\n', text=True, env=env,
                   stdout=subprocess.DEVNULL, check=True, timeout=20)
    try:
        subprocess.run([sys.executable, str(Path(__file__).with_name('secret_store_smoke.py'))],
                       env=env, check=True, timeout=60)
    finally:
        subprocess.run(['gnome-keyring-daemon', '--quit'], env=env,
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)

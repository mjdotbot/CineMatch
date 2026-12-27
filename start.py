"""Starts CineMatch. Run `python start.py` (or `python3 start.py` on a Mac).

The first time, it makes a private Python folder (.venv) and installs what's
needed. After that it just starts the app.
"""

import os
import subprocess
import sys
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PYTHON = ROOT / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
DONE = ROOT / ".venv" / "installed.txt"
NEEDED = ROOT / "requirements.txt"
PORT = "5002"


def main():
    if sys.version_info < (3, 11):
        sys.exit("CineMatch needs Python 3.11 or newer. Get it from https://www.python.org/downloads/")

    # Install again only if requirements.txt has changed.
    if not DONE.exists() or DONE.read_text() != NEEDED.read_text():
        print("First start: installing what CineMatch needs. This can take a few minutes.")
        venv.create(ROOT / ".venv", with_pip=True)
        subprocess.run([PYTHON, "-m", "pip", "install", "-q", "-r", NEEDED], check=True)
        DONE.write_text(NEEDED.read_text())

    print(f"\nCineMatch opens at http://127.0.0.1:{PORT}  (press Ctrl+C here to stop it)\n")
    command = [PYTHON, "-m", "uvicorn", "backend.app:app", "--host", "127.0.0.1", "--port", PORT, "--log-level", "warning"]
    try:
        sys.exit(subprocess.run(command, cwd=ROOT).returncode)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError:
        sys.exit("Installing didn't work. Check your internet connection and run this again.")

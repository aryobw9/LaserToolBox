"""Double-click launcher for BoxForge Studio (runs cleanly on Windows with no terminal window)."""
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
VENV_PYW = ROOT / ".venv" / "Scripts" / "pythonw.exe"
VENV_PY = ROOT / ".venv" / "Scripts" / "python.exe"

if __name__ == "__main__":
    exe = str(VENV_PYW if VENV_PYW.exists() else (VENV_PY if VENV_PY.exists() else sys.executable))
    env = os.environ.copy()
    env["PYTHONPATH"] = str(ROOT)
    subprocess.Popen([exe, "-m", "boxforge.main"], cwd=str(ROOT), env=env)

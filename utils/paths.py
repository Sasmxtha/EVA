import os, sys
from pathlib import Path

ROOT = Path(sys.executable).parent if getattr(sys,"frozen",False) else Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("LOCALAPPDATA",Path.home())) / "Elara"
DATA.mkdir(exist_ok=True)
FILES = DATA / "Files"
FILES.mkdir(exist_ok=True)

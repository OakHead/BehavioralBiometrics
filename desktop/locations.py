"""Separate read-only resources from writable application state."""
from pathlib import Path
import os
import sys


FROZEN = bool(getattr(sys, 'frozen', False))
PROJECT = Path(__file__).resolve().parent.parent
ASSETS = (Path(sys._MEIPASS) if FROZEN else PROJECT) / 'assets'


def data_dir():
    if not FROZEN:
        return PROJECT / 'data'
    local = Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData' / 'Local')
    return local / 'Behavioral Guard' / 'data'


DATA = data_dir()

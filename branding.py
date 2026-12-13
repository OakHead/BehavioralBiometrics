"""Shared app branding; the symbol contains no text or initials."""
from pathlib import Path
from PIL import ImageTk
from visuals import shield_art

APP_NAME = 'Behavioral Guard'
VERSION = '3.0.0'
STARTUP_TITLE = f'{APP_NAME} | Starting'
LOGO = Path(__file__).resolve().parent/'assets'/'shield.png'


def load_logo(root, size):
    if not LOGO.exists():
        return None
    return ImageTk.PhotoImage(shield_art(size), master=root)


def set_icon(root):
    root._guard_icon = load_logo(root, 64)
    if root._guard_icon is not None:
        root.iconphoto(True, root._guard_icon)

"""Korean, English and Chinese. The code has its texts in Korean, and texts.py has them in the other languages."""
import ctypes
import os
from robots import HOME
from robots.texts import TEXTS

PROGRAM = "Physical-AI-for-Anyone"
NAMES = {"ko": "한국어", "en": "English", "zh": "简体中文"}
FONTS = {"ko": "Malgun Gothic", "en": "Segoe UI", "zh": "Microsoft YaHei UI"}
FILE = HOME / "my" / "language.txt"


def wanted():
    """What was chosen in the window, otherwise the language of Windows."""
    try:
        name = os.environ.get("ROBOTS_LANGUAGE") or FILE.read_text().strip()
    except OSError:
        name = ""
    windows = {0x12: "ko", 0x04: "zh"}.get(ctypes.windll.kernel32.GetUserDefaultUILanguage() & 0x3FF, "en")
    return name if name in NAMES else windows


now = wanted()


def use(name):
    """From now on, and the next time as well."""
    global now
    now = name
    try:
        FILE.parent.mkdir(exist_ok=True)
        FILE.write_text(name)
    except OSError:         # a folder where nothing can be saved
        pass


def font():
    return FONTS[now]


def tr(text, *values):
    """The text in the language of now, with the values in the places of its {}."""
    if now != "ko":
        text = TEXTS.get(text, (text, text))[now == "zh"]
    return text.format(*values) if values else text


def every(text):
    """In all languages and in small letters: a script may use any of them."""
    return [version.lower() for version in (text, *TEXTS.get(text, ()))]

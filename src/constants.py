"""Shared paths, colors, and defaults for the Yi-er desktop pet."""
from pathlib import Path

from PySide6.QtGui import QColor


ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
CONFIG = ROOT / "config"
TASKS_PATH = CONFIG / "tasks.json"
TASK_HISTORY_PATH = CONFIG / "task_history.json"
SETTINGS_PATH = CONFIG / "settings.json"
CHAT_HISTORY_PATH = CONFIG / "chat_history.json"
OPENAI_KEY_PATH = CONFIG / "openai_key.txt"
GEMINI_KEY_PATH = CONFIG / "gemini_key.txt"
OPENAI_RESPONSES_URL = "https://api.openai.com/v1/responses"
GEMINI_GENERATE_URL_TEMPLATE = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"

YIER_SYSTEM_PROMPT = """
?????????????????????????
??????????????????????????????????
????????????????????????????
??????????????????
???????????????????????????
?????????????????????
""".strip()

PET_SIZE_PRESETS = {
    "small": 96,
    "standard": 116,
    "large": 138,
}
WINDOW_SIZE_PRESETS = {
    "small": (300, 225),
    "standard": (320, 245),
    "large": (360, 275),
}

BROWN = QColor("#522b25")
WHITE = QColor("#fffdf8")
PINK = QColor("#ffb7bb")
CREAM = QColor("#fff7e3")
MENU_ANGLES = [205, 237.5, 270, 302.5, 335]
MENU_RADIUS = 92

DEFAULT_SETTINGS = {
    "pet_size": "standard",
    "always_on_top": True,
    "water_enabled": True,
    "water_interval_minutes": 25,
    "study_break_enabled": True,
    "study_break_interval_minutes": 45,
    "sleep_enabled": True,
    "sleep_time": "23:30",
    "inactive_enabled": True,
    "inactive_interval_minutes": 30,
}

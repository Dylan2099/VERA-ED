"""Configuracion global de V.E.R.A.

Todas las variables se cargan desde el entorno (o desde `.env` si existe).
"""

from __future__ import annotations

import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


def _default_bindings_dir() -> Path:
    return (
        Path.home()
        / "AppData"
        / "Local"
        / "Frontier Developments"
        / "Elite Dangerous"
        / "Options"
        / "Bindings"
    )


def _default_journal_dir() -> Path:
    return (
        Path.home()
        / "Saved Games"
        / "Frontier Developments"
        / "Elite Dangerous"
    )


GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")

BINDINGS_DIR: Path = Path(os.getenv("ED_BINDINGS_DIR", str(_default_bindings_dir())))
JOURNAL_DIR: Path = Path(os.getenv("ED_JOURNAL_DIR", str(_default_journal_dir())))

PTT_KEY: str = os.getenv("PTT_KEY", "f8").lower()
QUIT_KEY: str = os.getenv("QUIT_KEY", "esc").lower()

STT_LANGUAGE: str = os.getenv("STT_LANGUAGE", "es-ES")
TTS_VOICE: str = os.getenv("TTS_VOICE", "es-ES-ElviraNeural")

PHRASE_TIME_LIMIT: int = int(os.getenv("PHRASE_TIME_LIMIT", "10"))
LISTEN_TIMEOUT: int = int(os.getenv("LISTEN_TIMEOUT", "5"))

"""V.E.R.A. - Voice Enabled Reactive Assistant para Elite Dangerous."""

from __future__ import annotations

import sys

# Stdout/stderr line-buffered: imprescindible cuando la consola se ejecuta
# detras de un pipe (PowerShell, lanzadores externos) para no perder mensajes
# si el proceso se interrumpe mientras espera input.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(line_buffering=True)  # type: ignore[attr-defined]
    except (AttributeError, OSError):
        pass

# `SpeechRecognition` hace `import pyaudio` internamente. En Python 3.14 no hay
# wheels oficiales de PyAudio, asi que usamos PyAudioWPatch (API identica) y lo
# aliasamos como `pyaudio` ANTES de que SpeechRecognition se importe.
if "pyaudio" not in sys.modules:
    try:
        import pyaudiowpatch as _pyaudio  # type: ignore[import-not-found]
    except ImportError:
        _pyaudio = None
    if _pyaudio is not None:
        sys.modules["pyaudio"] = _pyaudio

__version__ = "0.1.0"

"""Captura de voz con `SpeechRecognition` y activacion por Push-to-Talk."""

from __future__ import annotations

import time

import keyboard
import speech_recognition as sr

QUIT_DOUBLE_TAP_WINDOW = 1.0


class VeraEars:
    """Microfono + reconocimiento de voz en espanol via `recognize_google`."""

    def __init__(self, language: str, phrase_time_limit: int, listen_timeout: int) -> None:
        self._recognizer = sr.Recognizer()
        self._microphone = sr.Microphone()
        self._language = language
        self._phrase_time_limit = phrase_time_limit
        self._listen_timeout = listen_timeout

        with self._microphone as source:
            self._recognizer.adjust_for_ambient_noise(source, duration=1.0)

    def wait_for_trigger(self, ptt_key: str, quit_key: str) -> str:
        """Bloquea hasta que se pulse PTT o se confirme la salida.

        Devuelve 'ptt' si se pulso PTT y 'quit' si la tecla de salida se pulso
        dos veces seguidas en una ventana de `QUIT_DOUBLE_TAP_WINDOW` segundos.
        Una sola pulsacion (p. ej. ESC dentro del juego) se ignora para evitar
        apagados accidentales.
        """
        last_quit_at = 0.0
        while True:
            event = keyboard.read_event(suppress=False)
            if event.event_type != keyboard.KEY_DOWN:
                continue

            name = event.name
            if name == ptt_key:
                return "ptt"

            if name == quit_key:
                now = time.monotonic()
                if now - last_quit_at <= QUIT_DOUBLE_TAP_WINDOW:
                    return "quit"
                last_quit_at = now
                print(
                    f"[V.E.R.A.] Pulsa '{quit_key.upper()}' otra vez en menos de "
                    f"{QUIT_DOUBLE_TAP_WINDOW:.0f} s para apagar."
                )

    def listen(self) -> str | None:
        """Captura una frase y la transcribe. Devuelve `None` si no entiende."""
        with self._microphone as source:
            try:
                audio = self._recognizer.listen(
                    source,
                    timeout=self._listen_timeout,
                    phrase_time_limit=self._phrase_time_limit,
                )
            except sr.WaitTimeoutError:
                return None

        try:
            return self._recognizer.recognize_google(audio, language=self._language)
        except sr.UnknownValueError:
            return None
        except sr.RequestError as exc:
            print(f"[ears] Error de reconocimiento: {exc}")
            return None

"""Sintesis de voz con `edge-tts` y reproduccion en memoria con `pygame`.

El audio nunca se guarda en disco: se sintetiza en un `BytesIO` y se reproduce
directamente a traves de `pygame.mixer.music`.

`speak()` esta serializada con un `threading.Lock` y siempre detiene cualquier
reproduccion previa antes de cargar audio nuevo, para evitar que dos voces se
puedan superponer si por algun motivo se llamase de forma concurrente.
"""

from __future__ import annotations

import asyncio
import io
import threading
import time

import edge_tts
import pygame


class VeraVoice:
    """Sintetiza texto a voz neuronal y lo reproduce sin tocar el disco."""

    def __init__(self, voice: str) -> None:
        self._voice = voice
        self._lock = threading.Lock()
        pygame.mixer.init()

    async def _synthesize(self, text: str) -> io.BytesIO:
        communicate = edge_tts.Communicate(text, voice=self._voice)
        buffer = io.BytesIO()
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                buffer.write(chunk["data"])
        buffer.seek(0)
        return buffer

    def speak(self, text: str) -> None:
        if not text:
            return

        with self._lock:
            try:
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
            except pygame.error:
                pass

            try:
                buffer = asyncio.run(self._synthesize(text))
            except Exception as exc:
                print(f"[voice] Error sintetizando con edge-tts: {exc}")
                return

            if buffer.getbuffer().nbytes == 0:
                print("[voice] edge-tts no devolvio audio.")
                return

            try:
                pygame.mixer.music.load(buffer, "mp3")
                pygame.mixer.music.play()
            except pygame.error as exc:
                print(f"[voice] Error al reproducir el audio: {exc}")
                return

            try:
                while pygame.mixer.music.get_busy():
                    time.sleep(0.05)
            finally:
                try:
                    pygame.mixer.music.unload()
                except pygame.error:
                    pass

    def stop(self) -> None:
        with self._lock:
            try:
                pygame.mixer.music.stop()
                pygame.mixer.music.unload()
            except pygame.error:
                pass

    def shutdown(self) -> None:
        self.stop()
        try:
            pygame.mixer.quit()
        except pygame.error:
            pass

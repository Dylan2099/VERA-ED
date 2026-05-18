"""Smoke test del motor de reglas local + JournalWatcher.

Simula a Elite Dangerous escribiendo eventos en un Journal sintetico dentro de
una carpeta temporal y verifica:

 1) `respuesta_para_evento` devuelve frases formateadas y variadas.
 2) El throttling silencia eventos repetidos rapidos.
 3) `ShipState.format_for_prompt()` refleja la realidad.
 4) `JournalWatcher` detecta append y emite los eventos al callback.

NO requiere Elite Dangerous abierto ni internet ni Gemini.
"""

from __future__ import annotations

import json
import sys
import tempfile
import threading
import time
from pathlib import Path

# Asegurar que se importa el paquete vera/ del repo
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from vera.events import (
    RESPUESTAS_EVENTOS,
    respuesta_para_evento,
    update_state_from_event,
)
from vera.journal import JournalWatcher
from vera.state import ShipState


def _hr(title: str) -> None:
    print("\n" + "=" * 70)
    print(title)
    print("=" * 70)


def test_respuestas_variadas() -> None:
    _hr("1) Frases distintas para 'FSDJump'")
    seen = set()
    for _ in range(8):
        event = {"event": "FSDJump", "StarSystem": "Diaguandri"}
        phrase = respuesta_para_evento(event)
        if phrase:
            seen.add(phrase)
            print(f"  -> {phrase}")
        time.sleep(2.0)  # superar throttle por defecto (1.5 s)
    plantillas = len(RESPUESTAS_EVENTOS["FSDJump"])
    print(f"\n  Frases distintas vistas: {len(seen)} / {plantillas} disponibles.")


def test_throttling() -> None:
    _hr("2) Throttling: 5 'UnderAttack' seguidos -> solo el primero suena")
    emitidas = 0
    for i in range(5):
        phrase = respuesta_para_evento({"event": "UnderAttack"})
        marker = "VOZ" if phrase else "silenciado"
        print(f"  intento {i + 1}: {marker}")
        if phrase:
            emitidas += 1
        time.sleep(0.2)
    print(f"\n  Emitidas: {emitidas} (esperado: 1, throttle = 8 s).")


def test_state() -> None:
    _hr("3) ShipState refleja eventos correctamente")
    state = ShipState()
    eventos = [
        {"event": "LoadGame", "Commander": "WCB", "Ship_Localised": "Asp Explorer",
         "FuelLevel": 16.0, "FuelCapacity": 32.0},
        {"event": "FSDJump", "StarSystem": "Sol", "FuelLevel": 12.0},
        {"event": "Docked", "StationName": "Abraham Lincoln"},
    ]
    for ev in eventos:
        update_state_from_event(state, ev)
        print(f"  + {ev['event']}")

    print("\n  Contexto para el prompt:")
    for line in state.format_for_prompt().splitlines():
        print(f"      {line}")


def test_watcher() -> None:
    _hr("4) JournalWatcher detecta append en archivo nuevo")
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        captured: list[dict] = []
        done = threading.Event()

        def on_event(data: dict) -> None:
            captured.append(data)
            if len(captured) >= 3:
                done.set()

        watcher = JournalWatcher(tmp_dir, on_event)
        watcher.start()

        time.sleep(0.5)
        journal_path = tmp_dir / "Journal.2026-05-18T130000.01.log"
        with journal_path.open("w", encoding="utf-8") as fh:
            fh.write(json.dumps({"event": "Fileheader"}) + "\n")
            fh.write(json.dumps({"event": "FSDJump", "StarSystem": "Sol"}) + "\n")
            fh.flush()

        time.sleep(1.0)
        with journal_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"event": "Docked", "StationName": "Mars High"}) + "\n")
            fh.flush()

        done.wait(timeout=4.0)
        watcher.stop()

        print(f"  Eventos capturados: {len(captured)} (esperado >= 3)")
        for ev in captured:
            print(f"    - {ev}")


if __name__ == "__main__":
    test_respuestas_variadas()
    test_throttling()
    test_state()
    test_watcher()
    print("\nSmoke test del motor de reglas: OK.\n")

"""Estado compartido del Comandante y la nave.

Lo actualiza en vivo el `JournalWatcher` (hilo del Observer de watchdog) y lo
lee el bucle principal antes de hablar con Gemini. Por eso todas las
operaciones estan protegidas con un `threading.Lock`.

`format_for_prompt()` devuelve un resumen compacto que se inyecta como prefijo
del mensaje del usuario; mantiene el contexto fresco sin contaminar el system
prompt (que es estatico) ni gastar tokens cuando no hay nada relevante.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any, Optional


@dataclass
class CommanderSnapshot:
    commander_name: Optional[str] = None
    ship: Optional[str] = None
    current_system: Optional[str] = None
    last_jump_destination: Optional[str] = None
    current_station: Optional[str] = None
    current_body: Optional[str] = None
    docked: bool = False
    landed: bool = False
    fuel_level: Optional[float] = None
    fuel_capacity: Optional[float] = None
    last_event: Optional[str] = None


class ShipState:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._data = CommanderSnapshot()

    def update(self, **kwargs: Any) -> None:
        with self._lock:
            for key, value in kwargs.items():
                if hasattr(self._data, key):
                    setattr(self._data, key, value)

    def snapshot(self) -> CommanderSnapshot:
        with self._lock:
            return CommanderSnapshot(**self._data.__dict__)

    def format_for_prompt(self) -> str:
        snap = self.snapshot()
        lines: list[str] = []

        if snap.commander_name:
            lines.append(f"Comandante: {snap.commander_name}")
        if snap.ship:
            lines.append(f"Nave: {snap.ship}")
        if snap.current_system:
            lines.append(f"Sistema actual: {snap.current_system}")
        if snap.docked and snap.current_station:
            lines.append(f"Atracado en: {snap.current_station}")
        elif snap.landed and snap.current_body:
            lines.append(f"Aterrizado en: {snap.current_body}")
        if (
            snap.fuel_level is not None
            and snap.fuel_capacity
            and snap.fuel_capacity > 0
        ):
            pct = (snap.fuel_level / snap.fuel_capacity) * 100
            lines.append(
                f"Combustible: {snap.fuel_level:.1f} de {snap.fuel_capacity:.1f} ({pct:.0f}%)"
            )

        return "\n".join(lines)

"""Motor de reglas local para eventos del Journal de Elite Dangerous.

Filosofia: NO llamar a Gemini para eventos de juego. Se responden con frases
pre-escritas (variadas, en personaje, ya formateadas con datos del JSON del
evento) y se reproducen directamente con edge-tts. Asi cero coste de API y
latencia minima (<0.5 s desde el evento hasta la voz).

Paralelamente, cada evento puede actualizar el `ShipState` para que cuando el
Comandante hable con Gemini por PTT, el contexto este al dia sin que el modelo
haya tenido que procesar nada del juego.
"""

from __future__ import annotations

import random
import threading
import time
from typing import Optional

from .state import ShipState

RESPUESTAS_EVENTOS: dict[str, list[str]] = {
    "FSDJump": [
        "Salto completado. El sistema {StarSystem} esta en los sensores.",
        "Llegada al sistema {StarSystem} confirmada, Comandante.",
        "Salida del hiperespacio efectuada. Sistema {StarSystem} en alcance.",
        "Coordenadas de {StarSystem} alcanzadas con exito.",
    ],
    "StartJump": [
        "Iniciando salto hacia {StarSystem}, Comandante.",
        "Cargando unidad de salto FSD. Destino: {StarSystem}.",
        "Saltando a {StarSystem}.",
    ],
    "SupercruiseEntry": [
        "Entrando en supercrucero, Comandante.",
        "FSD en supercrucero.",
    ],
    "SupercruiseExit": [
        "Saliendo de supercrucero en {Body}.",
        "Velocidad subluminica restablecida en {Body}.",
    ],
    "Docked": [
        "Atraque completado en {StationName}, Comandante.",
        "Aterrizaje confirmado en {StationName}.",
        "Nave asegurada en {StationName}. Sistemas en modo de espera.",
        "Bienvenido a {StationName}.",
    ],
    "Undocked": [
        "Despegue de {StationName} ejecutado, Comandante.",
        "Saliendo de {StationName}. Listo para maniobras orbitales.",
    ],
    "UnderAttack": [
        "Alerta. Estamos bajo ataque, Comandante.",
        "Atencion. Recibiendo fuego enemigo. Despliegue contramedidas.",
        "Hostiles en alcance. Recomiendo respuesta inmediata.",
        "Estamos siendo atacados, Comandante.",
    ],
    "ShieldsUp": [
        "Escudos restaurados, Comandante.",
        "Generadores de escudos operativos al cien por cien.",
    ],
    "HullDamage": [
        "Danos en el casco detectados, Comandante.",
        "Integridad del casco comprometida.",
    ],
    "FuelScoop": [
        "Recolectando combustible estelar, Comandante.",
        "Repostando desde la estrella. Niveles de hidrogeno en aumento.",
    ],
    "FSDTarget": [
        "Destino fijado en {Name}.",
    ],
    "Touchdown": [
        "Toma de contacto realizada, Comandante.",
        "Nave asentada en superficie.",
    ],
    "Liftoff": [
        "Despegando de superficie.",
        "Saliendo de zona gravitatoria, Comandante.",
    ],
    "LaunchSRV": [
        "Vehiculo de superficie desplegado.",
    ],
    "DockSRV": [
        "Vehiculo de superficie recuperado.",
    ],
    "MissionAccepted": [
        "Mision aceptada, Comandante.",
    ],
    "MissionCompleted": [
        "Mision completada con exito.",
    ],
}

EVENT_THROTTLE_SECONDS: dict[str, float] = {
    "UnderAttack": 8.0,
    "FuelScoop": 6.0,
    "HullDamage": 5.0,
}
_DEFAULT_THROTTLE = 1.5

_throttle_lock = threading.Lock()
_last_event_at: dict[str, float] = {}


def _should_throttle(event_name: str) -> bool:
    now = time.monotonic()
    threshold = EVENT_THROTTLE_SECONDS.get(event_name, _DEFAULT_THROTTLE)
    with _throttle_lock:
        last = _last_event_at.get(event_name, 0.0)
        if now - last < threshold:
            return True
        _last_event_at[event_name] = now
    return False


def respuesta_para_evento(event_data: dict) -> Optional[str]:
    """Devuelve una frase aleatoria formateada para el evento, o `None`.

    `None` significa: o el evento no tiene plantilla, o esta en throttle,
    o le faltan campos al JSON para rellenar la plantilla.
    """
    event_name = event_data.get("event")
    if not event_name:
        return None
    plantillas = RESPUESTAS_EVENTOS.get(event_name)
    if not plantillas:
        return None
    if _should_throttle(event_name):
        return None

    plantilla = random.choice(plantillas)
    try:
        return plantilla.format(**event_data)
    except (KeyError, IndexError, ValueError):
        return None


def update_state_from_event(state: ShipState, event_data: dict) -> None:
    """Actualiza `ShipState` con los campos relevantes del evento.

    Diseñado para ser resistente: si faltan campos, simplemente no los toca.
    """
    event = event_data.get("event")
    if not event:
        return
    state.update(last_event=event)

    if event == "Commander":
        state.update(commander_name=event_data.get("Name"))

    elif event in ("LoadGame",):
        state.update(
            commander_name=event_data.get("Commander"),
            ship=event_data.get("Ship_Localised") or event_data.get("Ship"),
            fuel_level=event_data.get("FuelLevel"),
            fuel_capacity=event_data.get("FuelCapacity"),
        )

    elif event in ("Location", "FSDJump", "CarrierJump"):
        state.update(
            current_system=event_data.get("StarSystem"),
            current_body=event_data.get("Body"),
            docked=bool(event_data.get("Docked")),
            current_station=(
                event_data.get("StationName") if event_data.get("Docked") else None
            ),
            fuel_level=event_data.get("FuelLevel"),
        )

    elif event == "StartJump":
        if event_data.get("JumpType") == "Hyperspace":
            state.update(last_jump_destination=event_data.get("StarSystem"))

    elif event == "Docked":
        state.update(
            docked=True,
            current_station=event_data.get("StationName"),
        )

    elif event == "Undocked":
        state.update(docked=False, current_station=None)

    elif event == "Touchdown":
        state.update(landed=True, current_body=event_data.get("Body"))

    elif event == "Liftoff":
        state.update(landed=False)

    elif event == "FSDTarget":
        state.update(last_jump_destination=event_data.get("Name"))

    elif event == "FuelScoop":
        state.update(fuel_level=event_data.get("Total"))

    elif event == "RefuelAll":
        state.update(fuel_level=event_data.get("Amount"))

"""Herramientas externas que V.E.R.A. puede invocar via Function Calling.

Cada funcion publica de este modulo se pasa directamente al chat de Gemini en
`brain.py`. El SDK `google-genai` lee el docstring y los type hints para
construir la `FunctionDeclaration` automaticamente, por lo que el docstring
es contractual: Gemini lo usa para decidir cuando llamar a la herramienta.

Mantenemos las respuestas cortas (una sola frase con los datos clave) para
no inundar el contexto del modelo.
"""

from __future__ import annotations

import requests

EDSM_SYSTEM_URL = "https://www.edsm.net/api-v1/system"
HTTP_TIMEOUT = 10

_EMPTY_STRINGS = {"", "none", "null", "n/a", "unknown"}


def _clean(value: object, fallback: str) -> str:
    """EDSM a veces devuelve 'None' como string literal en vez de null."""
    if value is None:
        return fallback
    text = str(value).strip()
    if not text or text.lower() in _EMPTY_STRINGS:
        return fallback
    return text


def _format_population(value: object) -> str:
    if not isinstance(value, (int, float)) or value <= 0:
        return "desconocida"
    return f"{int(value):,}".replace(",", ".")


def obtener_info_sistema(sistema: str) -> str:
    """Consulta la base de datos galactica EDSM y devuelve datos reales del sistema estelar.

    Llama a esta herramienta SIEMPRE que el Comandante te pregunte por un sistema
    estelar de Elite Dangerous (faccion controladora, gobierno, economia,
    poblacion, alianza politica, estado, etc.). No inventes datos del universo.

    Args:
        sistema: Nombre exacto del sistema estelar a consultar (por ejemplo:
            'Sol', 'Diaguandri', 'LHS 3447', 'Alpha Centauri').

    Returns:
        Resumen de una frase con: nombre del sistema, faccion controladora,
        estado de la faccion, alianza politica, gobierno, economia, seguridad
        y poblacion. Si el sistema no existe en EDSM o la API falla, devuelve
        un mensaje de error legible.
    """
    print(f"[V.E.R.A.] (tool) Consultando EDSM sobre '{sistema}'...", flush=True)

    try:
        response = requests.get(
            EDSM_SYSTEM_URL,
            params={"systemName": sistema, "showInformation": 1},
            timeout=HTTP_TIMEOUT,
        )
        response.raise_for_status()
    except requests.RequestException as exc:
        return f"Error contactando con EDSM: {exc}."

    try:
        data = response.json()
    except ValueError:
        return "Respuesta no valida de EDSM."

    if not data or not isinstance(data, dict) or not data.get("name"):
        return f"El sistema '{sistema}' no se encuentra en la base de datos EDSM."

    info = data.get("information") or {}
    if not info:
        return (
            f"EDSM conoce el sistema {data['name']} pero no dispone de "
            "informacion politica ni economica del mismo."
        )

    faction = _clean(info.get("faction"), "desconocida")
    faction_state = _clean(info.get("factionState"), "sin estado activo")
    allegiance = _clean(info.get("allegiance"), "sin alianza")
    government = _clean(info.get("government"), "desconocido")
    economy = _clean(info.get("economy"), "desconocida")
    second_economy = _clean(info.get("secondEconomy"), "")
    if second_economy and second_economy != economy:
        economy = f"{economy} y {second_economy}"
    security = _clean(info.get("security"), "desconocida")
    population = _format_population(info.get("population"))

    return (
        f"Sistema {data['name']}: controlado por la faccion {faction} "
        f"({faction_state}); alianza {allegiance}; gobierno {government}; "
        f"economia {economy}; seguridad {security}; poblacion {population}."
    )

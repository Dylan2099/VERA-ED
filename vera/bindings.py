"""Lectura del archivo `.binds` mas reciente de Elite Dangerous.

Elite guarda los keybinds en XML dentro de:
  %LOCALAPPDATA%\\Frontier Developments\\Elite Dangerous\\Options\\Bindings\\

Cada control sigue la forma:
  <NombreDelControl>
    <Primary Device="Keyboard" Key="Key_A"/>
    <Secondary Device="{NoDevice}" Key=""/>
  </NombreDelControl>
"""

from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

NO_DEVICE = "{NoDevice}"


def find_latest_binds(bindings_dir: Path) -> Path | None:
    """Devuelve el `.binds` con fecha de modificacion mas reciente."""
    if not bindings_dir.is_dir():
        return None
    candidates = sorted(
        bindings_dir.glob("*.binds"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return candidates[0] if candidates else None


def parse_bindings(binds_path: Path) -> dict[str, str]:
    """Extrae el mapeo `control -> tecla legible` del archivo `.binds`.

    Solo se conservan controles con un `Primary` valido (con dispositivo y tecla).
    """
    tree = ET.parse(binds_path)
    root = tree.getroot()
    mapping: dict[str, str] = {}

    for control in root:
        primary = control.find("Primary")
        if primary is None:
            continue
        device = primary.get("Device", "")
        key = primary.get("Key", "")
        if not key or device == NO_DEVICE:
            continue

        readable = key.removeprefix("Key_")
        if device and device != "Keyboard":
            readable = f"{device}:{readable}"

        modifiers = [
            mod.get("Key", "").removeprefix("Key_")
            for mod in primary.findall("Modifier")
            if mod.get("Key")
        ]
        if modifiers:
            readable = " + ".join(modifiers + [readable])

        mapping[control.tag] = readable

    return mapping


def format_bindings(bindings: dict[str, str], limit: int = 120) -> str:
    """Convierte el mapeo en un bloque de texto legible para el prompt."""
    if not bindings:
        return "(sin mapeos detectados)"
    items = list(bindings.items())[:limit]
    return "\n".join(f"- {name}: {key}" for name, key in items)


def load_bindings_context(bindings_dir: Path) -> tuple[str, str | None]:
    """Devuelve `(texto_para_prompt, nombre_archivo)` o un fallback si no hay binds."""
    latest = find_latest_binds(bindings_dir)
    if latest is None:
        return "(no se encontro ningun archivo .binds)", None
    try:
        bindings = parse_bindings(latest)
    except ET.ParseError as exc:
        return f"(archivo .binds corrupto: {exc})", latest.name
    return format_bindings(bindings), latest.name

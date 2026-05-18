"""Diagnostico de V.E.R.A.

Uso:
    python -m vera.diag

Comprueba la carpeta de Bindings de Elite Dangerous, lista los archivos `.binds`
encontrados (si los hay), e intenta parsear el mas reciente.
"""

from __future__ import annotations

import datetime as _dt
from pathlib import Path

from . import config
from .bindings import find_latest_binds, parse_bindings


def _fmt_mtime(path: Path) -> str:
    return _dt.datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds")


def main() -> None:
    bind_dir = config.BINDINGS_DIR
    print("V.E.R.A. - Diagnostico de Bindings")
    print("=" * 60)
    print(f"Ruta esperada: {bind_dir}")
    print()

    if not bind_dir.exists():
        print("[X] La carpeta NO existe.")
        print()
        print("Esto NO depende del launcher (Epic/Steam/Frontier): la ruta es")
        print("la misma en todos. La carpeta solo se crea cuando guardas un")
        print("preset personalizado de controles en el juego.")
        print()
        print("Como generarla:")
        print("  1. Lanza Elite Dangerous.")
        print("  2. Menu principal -> Opciones -> Controles.")
        print("  3. Pulsa 'GUARDAR COMO' (o cambia cualquier tecla) y crea un")
        print("     preset con el nombre que quieras (p. ej. 'VERA').")
        print("  4. Sal del juego y vuelve a lanzar V.E.R.A.")
        return

    print("[OK] La carpeta existe.")
    binds = sorted(bind_dir.glob("*.binds"), key=lambda p: p.stat().st_mtime, reverse=True)

    if not binds:
        print("[X] No hay archivos .binds dentro.")
        print()
        print("Entra a Elite -> Opciones -> Controles y guarda un preset personalizado.")
        return

    print(f"[OK] Encontrados {len(binds)} archivo(s) .binds:")
    for b in binds:
        print(f"  - {b.name:<40} {b.stat().st_size:>8} bytes   mod: {_fmt_mtime(b)}")
    print()

    latest = binds[0]
    print(f"Mas reciente: {latest.name}")
    try:
        mapping = parse_bindings(latest)
    except Exception as exc:
        print(f"[X] Error al parsear: {exc}")
        return

    print(f"[OK] Controles con Primary binding valido: {len(mapping)}")
    print()
    print("Primeros 15:")
    for name, key in list(mapping.items())[:15]:
        print(f"  - {name}: {key}")
    if len(mapping) > 15:
        print(f"  ... y {len(mapping) - 15} mas")


if __name__ == "__main__":
    main()

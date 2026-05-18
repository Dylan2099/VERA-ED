"""Monitor del Journal de Elite Dangerous con `watchdog`.

Elite escribe el Journal como una lista de objetos JSON delimitados por
saltos de linea (formato JSON Lines), uno por evento. Cada partida crea un
archivo nuevo `Journal.<timestamp>.<part>.log`.

Estrategia:
- Al arrancar V.E.R.A. localizamos el Journal mas reciente y nos colocamos
  AL FINAL (no replay historico de la sesion).
- `watchdog` notifica modificaciones del archivo activo: leemos las lineas
  nuevas desde la posicion guardada y disparamos el callback con cada JSON.
- Si Elite crea un Journal nuevo (nueva sesion mientras V.E.R.A. esta arriba)
  cambiamos al nuevo archivo y leemos desde el principio.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Callable, Optional

from watchdog.events import FileSystemEvent, FileSystemEventHandler
from watchdog.observers import Observer

JournalCallback = Callable[[dict], None]


def find_latest_journal(journal_dir: Path) -> Optional[Path]:
    if not journal_dir.is_dir():
        return None
    candidates = sorted(
        journal_dir.glob("Journal.*.log"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    return candidates[0] if candidates else None


def _is_journal_file(path: Path) -> bool:
    return path.suffix == ".log" and path.name.startswith("Journal.")


class JournalWatcher:
    """Tail del Journal activo + deteccion de Journals nuevos."""

    def __init__(self, journal_dir: Path, on_event: JournalCallback) -> None:
        self._journal_dir = journal_dir
        self._on_event = on_event
        self._observer: Optional[Observer] = None
        self._current_path: Optional[Path] = None
        self._file_pos: int = 0
        self._lock = threading.Lock()

    def start(self) -> bool:
        """Arranca el watcher. Devuelve `True` si la carpeta existe."""
        if not self._journal_dir.is_dir():
            print(f"[journal] Carpeta no encontrada: {self._journal_dir}")
            return False

        latest = find_latest_journal(self._journal_dir)
        if latest is not None:
            self._current_path = latest
            self._file_pos = latest.stat().st_size
            print(f"[journal] Monitorizando '{latest.name}' (eventos nuevos solo).")
        else:
            print("[journal] No hay journal todavia. Esperando a que Elite genere uno.")

        handler = _JournalHandler(self)
        self._observer = Observer()
        self._observer.schedule(handler, str(self._journal_dir), recursive=False)
        self._observer.start()
        return True

    def stop(self) -> None:
        if self._observer is not None:
            try:
                self._observer.stop()
                self._observer.join(timeout=2.0)
            except Exception:
                pass
            self._observer = None

    def _switch_to(self, path: Path) -> None:
        with self._lock:
            self._current_path = path
            self._file_pos = 0
        print(f"[journal] Nuevo journal detectado: '{path.name}'.")

    def _read_pending(self) -> None:
        with self._lock:
            path = self._current_path
            start = self._file_pos
        if path is None or not path.exists():
            return

        try:
            with path.open("r", encoding="utf-8") as fh:
                fh.seek(start)
                lines = fh.readlines()
                end_pos = fh.tell()
        except OSError as exc:
            print(f"[journal] Error leyendo {path.name}: {exc}")
            return

        with self._lock:
            if self._current_path == path:
                self._file_pos = end_pos

        for raw in lines:
            raw = raw.strip()
            if not raw:
                continue
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                continue
            try:
                self._on_event(data)
            except Exception as exc:
                print(f"[journal] Error en callback: {exc}")


class _JournalHandler(FileSystemEventHandler):
    def __init__(self, watcher: JournalWatcher) -> None:
        self._watcher = watcher

    def on_modified(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        path = Path(event.src_path)
        if not _is_journal_file(path):
            return
        with self._watcher._lock:
            current = self._watcher._current_path
        if current is not None and path == current:
            self._watcher._read_pending()

    def on_created(self, event: FileSystemEvent) -> None:
        if event.is_directory:
            return
        path = Path(event.src_path)
        if not _is_journal_file(path):
            return
        self._watcher._switch_to(path)
        self._watcher._read_pending()

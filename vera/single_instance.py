"""Garantia de instancia unica.

En Windows usa un Mutex con nombre (kernel32.CreateMutexW). Cuando el proceso
muere por cualquier motivo, el sistema operativo libera el handle, asi que no
quedan archivos de lock huerfanos.

En otras plataformas cae a `fcntl.flock` sobre un fichero en `~/.<name>.lock`.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ERROR_ALREADY_EXISTS = 183


class SingleInstanceError(RuntimeError):
    """Otra instancia ya tiene el lock."""


class SingleInstance:
    def __init__(self, name: str = "vera") -> None:
        self._name = name
        self._win_handle = None
        self._unix_fh = None
        self._lock_path = Path.home() / f".{name}.lock"

    def __enter__(self) -> "SingleInstance":
        if sys.platform == "win32":
            self._acquire_windows()
        else:
            self._acquire_unix()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.release()

    def _acquire_windows(self) -> None:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        mutex_name = f"Global\\{self._name}-single-instance"
        handle = kernel32.CreateMutexW(None, False, mutex_name)
        last_error = kernel32.GetLastError()
        if not handle:
            raise SingleInstanceError(
                f"No se pudo crear el mutex de instancia unica (GetLastError={last_error})."
            )
        if last_error == ERROR_ALREADY_EXISTS:
            kernel32.CloseHandle(handle)
            raise SingleInstanceError(
                "Ya hay una instancia de V.E.R.A. en ejecucion. "
                "Cierra la otra ventana antes de lanzar una nueva."
            )
        self._win_handle = handle

    def _acquire_unix(self) -> None:
        import fcntl

        self._unix_fh = self._lock_path.open("w")
        self._unix_fh.write(str(os.getpid()))
        self._unix_fh.flush()
        try:
            fcntl.flock(self._unix_fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc:
            self._unix_fh.close()
            self._unix_fh = None
            raise SingleInstanceError(
                "Ya hay una instancia de V.E.R.A. en ejecucion."
            ) from exc

    def release(self) -> None:
        if self._win_handle is not None:
            import ctypes

            ctypes.windll.kernel32.CloseHandle(self._win_handle)
            self._win_handle = None
        if self._unix_fh is not None:
            try:
                import fcntl

                fcntl.flock(self._unix_fh, fcntl.LOCK_UN)
            except Exception:
                pass
            self._unix_fh.close()
            self._unix_fh = None
            self._lock_path.unlink(missing_ok=True)

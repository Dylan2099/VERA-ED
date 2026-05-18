# Changelog

Todos los cambios relevantes de V.E.R.A. quedarán reflejados aquí.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/)
y el proyecto usa versionado semántico ([SemVer](https://semver.org/lang/es/)).

## [Unreleased]

## [0.2.0] - 2026-05-18

### Añadido

- **Motor de Reglas Local** (`vera/events.py`, `vera/journal.py`, `vera/state.py`).
  Eventos del Journal de Elite Dangerous (`FSDJump`, `Docked`, `UnderAttack`,
  `FuelScoop`, etc.) se vocalizan con frases pre-escritas variadas **sin
  llamar a Gemini**: coste API = 0 €, latencia < 0,5 s.
- **`ShipState` thread-safe** que se actualiza en vivo desde el Journal y se
  inyecta como contexto en cada turno PTT a Gemini.
- **Function Calling** con Gemini (`vera/tools.py`): herramienta
  `obtener_info_sistema` que consulta la API de EDSM y devuelve facción,
  alianza, gobierno, economía, seguridad y población reales de cualquier
  sistema estelar del juego.
- **Single-instance lock** con mutex global de Windows
  (`vera/single_instance.py`). Impide dos V.E.R.A. en paralelo (no más voces
  solapadas).
- **Doble pulsación de ESC** para apagado, evitando apagados accidentales por
  el ESC que el Comandante usa dentro del juego.
- **`vera/diag.py`** (`python -m vera.diag`): diagnostica la carpeta de
  Bindings y muestra cuántos controles tiene el preset activo.
- **Smoke test sintético** del motor de reglas en `scripts/smoke_journal.py`.
- **Throttling por tipo de evento** para no vocalizar `UnderAttack` 20 veces
  seguidas si Elite escupe el evento en ráfaga.
- `LICENSE` MIT y `CHANGELOG.md`.

### Cambiado

- **Migrado de `google-generativeai` (deprecated) a `google-genai`** (paquete
  moderno). Sin warnings de deprecación, API actual.
- **PTT por defecto: F12 → F8**. F12 chocaba con Steam Overlay y NVIDIA
  ShadowPlay.
- **Manual Function Calling** en lugar de AFC del SDK: control total y
  feedback en consola de cada llamada a herramienta.
- README reescrito por completo con guía de inicio, tabla de comandos por
  voz, lista de eventos, diagnóstico y arquitectura.

### Arreglado

- Bug de encoding en EDSM (`"None"` literal aparecía como `(None)` en la
  salida en vez de "sin estado activo").
- Apagados accidentales al pulsar ESC en el juego.
- Output bufferizado que impedía ver los prints en algunas consolas.
- Compatibilidad con Python 3.14: `pygame` → `pygame-ce`, `PyAudio` →
  `PyAudioWPatch` (ambos con wheels nativas para 3.14, sin compilación).

## [0.1.0] - 2026-05-18

### Añadido

- MVP inicial: bucle PTT con `keyboard`, STT con `SpeechRecognition` +
  `recognize_google` en español, cerebro Gemini, TTS con `edge-tts` reproducido
  en memoria con pygame.
- Parser del `.binds` activo de Elite Dangerous, inyectado al system prompt.
- Estructura modular en paquete `vera/`.

[Unreleased]: https://github.com/Dylan2099/VERA-ED/compare/v0.2.0...HEAD
[0.2.0]: https://github.com/Dylan2099/VERA-ED/releases/tag/v0.2.0
[0.1.0]: https://github.com/Dylan2099/VERA-ED/releases/tag/v0.1.0

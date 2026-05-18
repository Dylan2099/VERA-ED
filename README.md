# V.E.R.A. — Voice Enabled Reactive Assistant

> IA de a bordo local para **Elite Dangerous**: te escucha por micrófono,
> responde con voz neuronal, conoce tus controles del juego, consulta la
> galaxia en tiempo real y reacciona a los eventos de tu nave **sin gastar
> llamadas a la API** para los avisos rutinarios.

```
 __     ________ ____      _
 \ \   / / ____|  _ \    / \
  \ \ / /|  _| | |_) |  / _ \
   \ V / | |___|  _ <  / ___ \
    \_/  |_____|_| \_\/_/   \_\
 Voice Enabled Reactive Assistant
```

---

## Tabla de contenidos

- [Características](#características)
- [Arquitectura](#arquitectura)
- [Requisitos](#requisitos)
- [Instalación rápida](#instalación-rápida)
- [Configuración](#configuración)
- [Uso](#uso)
- [Eventos vocalizados del Journal](#eventos-vocalizados-del-journal)
- [Diagnóstico y resolución de problemas](#diagnóstico-y-resolución-de-problemas)
- [Estructura del proyecto](#estructura-del-proyecto)
- [Roadmap](#roadmap)
- [Licencia](#licencia)

---

## Características

| | |
|---|---|
| **Oídos** | `SpeechRecognition` + Google STT en español. Push-to-Talk con tecla configurable (F8 por defecto). |
| **Cerebro** | Google **Gemini 3.1 Flash Lite** vía `google-genai` (paquete moderno, no deprecated). System prompt en español, militar y conciso. |
| **Function Calling** | Tool `obtener_info_sistema` contra la API de **EDSM**: facción controladora, gobierno, economía, seguridad y población reales del sistema que le preguntes. |
| **Motor de Reglas Local** | Monitor del **Journal** del juego con `watchdog`. Eventos como `FSDJump`, `Docked`, `UnderAttack`, `FuelScoop`… disparan frases pre-escritas **sin llamar a Gemini** (coste 0, latencia < 0,5 s). |
| **Estado del Comandante** | `ShipState` thread-safe (sistema, estación, combustible…) inyectado al prompt de Gemini en cada turno PTT. |
| **Boca** | `edge-tts` (voz neuronal `es-ES-ElviraNeural`) reproducido en memoria con `pygame-ce`. **Cero archivos de audio en disco.** |
| **Contexto real** | Lee el `.binds` activo de Elite y pasa el mapeo de 200+ controles a Gemini para que pueda decirte qué tecla usar. |
| **Single-instance** | Mutex global de Windows impide arrancar dos V.E.R.A. en paralelo (no más voces solapadas). |
| **Apagado seguro** | Doble pulsación de ESC (en < 1 s) para evitar apagados accidentales por el ESC que usas en el juego. |

---

## Arquitectura

```
                       ┌──────────────┐
                       │  Elite       │
                       │  Dangerous   │
                       └──┬───────┬───┘
            Journal.log   │       │  Bindings/*.binds
                          ▼       ▼
            ┌─────────────────────────────────┐
            │           V.E.R.A.              │
            │                                 │
            │  ┌───────────┐    ┌───────────┐ │
            │  │ Watchdog  │───▶│ ShipState │ │
            │  │ Journal   │    └─────┬─────┘ │
            │  └─────┬─────┘          │       │
            │        │ frase local    │       │
            │        ▼                ▼       │
            │  ┌───────────┐    ┌───────────┐ │
            │  │   Voice   │    │   Brain   │ │
            │  │ (edge-tts)│◀───│  (Gemini) │ │
            │  └─────▲─────┘    └─────▲─────┘ │
            │        │                │       │
            │        │  texto         │ texto │
            │        │                │       │
            │  ┌─────┴─────┐    ┌─────┴─────┐ │
            │  │  Speaker  │    │   Ears    │ │
            │  └───────────┘    │  (STT)    │ │
            │                   └─────▲─────┘ │
            │                         │       │
            └─────────────────────────┼───────┘
                                      │ F8 PTT
                                ┌─────┴─────┐
                                │ Comandante│
                                └───────────┘
```

**Dos rutas de respuesta**:

1. **Reactiva (sin Gemini)**: evento del Journal → motor de reglas → frase aleatoria → voz. *~300 ms*.
2. **Proactiva (con Gemini)**: F8 → STT → Gemini (+ herramienta EDSM si procede) → voz. *2–5 s*.

El estado del Comandante alimenta a Gemini en cada turno PTT, así sabe siempre dónde estás aunque tú no se lo digas.

---

## Requisitos

- **Windows 10 / 11** (las rutas y el mutex usan APIs de Windows).
- **Python 3.10–3.14** (probado en 3.14).
- **Micrófono** funcional y altavoces.
- **API key de Google AI Studio** (gratis): <https://aistudio.google.com/app/apikey>.
- **Elite Dangerous instalado** (Epic, Steam o Frontier — da igual).

---

## Instalación rápida

```powershell
# 1. Clona el repo
git clone https://github.com/Dylan2099/VERA-ED.git
cd VERA-ED

# 2. Crea el venv e instala dependencias
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 3. Configura tu API key
copy .env.example .env
notepad .env   # pega tu GEMINI_API_KEY

# 4. Lanza V.E.R.A.
python -m vera
```

> **Lánzalo como Administrador** si quieres que `keyboard` capture F8 mientras Elite está en pantalla completa.

---

## Configuración

Todo se configura desde `.env` (o variables de entorno equivalentes).

| Variable            | Por defecto                   | Descripción                                                                                  |
|---------------------|-------------------------------|----------------------------------------------------------------------------------------------|
| `GEMINI_API_KEY`    | *(obligatorio)*               | API key de Google AI Studio.                                                                 |
| `GEMINI_MODEL`      | `gemini-3.1-flash-lite`       | Modelo de Gemini (capa gratuita).                                                            |
| `PTT_KEY`           | `f8`                          | Tecla Push-to-Talk. F12 puede chocar con Steam Overlay / NVIDIA, por eso F8 es el default.   |
| `QUIT_KEY`          | `esc`                         | Tecla de apagado. Requiere **doble pulsación en < 1 s** para evitar accidentes con el juego. |
| `STT_LANGUAGE`      | `es-ES`                       | Idioma del reconocedor de Google.                                                            |
| `TTS_VOICE`         | `es-ES-ElviraNeural`          | Voz neuronal de edge-tts. Lista completa: `edge-tts --list-voices`.                          |
| `PHRASE_TIME_LIMIT` | `10`                          | Segundos máximos por turno de voz.                                                           |
| `LISTEN_TIMEOUT`    | `5`                           | Segundos de espera al inicio de la frase tras pulsar PTT.                                    |
| `ED_BINDINGS_DIR`   | `%LOCALAPPDATA%\...\Bindings` | Sobrescribe la ruta de los `.binds`.                                                         |
| `ED_JOURNAL_DIR`    | `%USERPROFILE%\Saved Games\...` | Sobrescribe la ruta del Journal.                                                           |

---

## Uso

1. Arranca V.E.R.A.: `python -m vera`.
2. (Opcional) Arranca **Elite Dangerous**. V.E.R.A. detectará tus eventos del Journal y vocalizará los relevantes automáticamente.
3. Pulsa **F8** para hablarle. Habla y haz una pausa cuando termines la frase.
4. V.E.R.A. responderá con voz neuronal. Si tu pregunta requiere datos reales del universo, consultará EDSM.
5. Para apagarla: **ESC dos veces** seguidas.

### Ejemplos de comandos por voz

| Comandante                                   | V.E.R.A.                                                                                                  | Llama a Gemini | Llama a EDSM |
|----------------------------------------------|-----------------------------------------------------------------------------------------------------------|:--------------:|:------------:|
| *"¿Qué sabes del sistema Diaguandri?"*       | "Centro de alta tecnología y refinería bajo control de la facción EXO, con diez millones de habitantes…" | ✓              | ✓            |
| *"¿Dónde estoy?"*                            | "Comandante, se encuentra actualmente en Sol, atracado en Abraham Lincoln."                              | ✓              | ✗ (estado)   |
| *"¿Cómo recojo el tren de aterrizaje?"*      | "Tecla L para repliegue del tren de aterrizaje, Comandante."                                              | ✓              | ✗ (bindings) |
| *"¿Qué tal vas hoy?"*                        | "Sistemas operativos al cien por cien, Comandante."                                                       | ✓              | ✗            |
| (Saltas a un sistema en el juego)            | "Llegada al sistema X confirmada, Comandante." *(automático, sin tocar mic)*                              | ✗ (regla local)| ✗            |
| (Te atacan)                                  | "Alerta. Estamos bajo ataque, Comandante." *(automático)*                                                 | ✗ (regla local)| ✗            |

---

## Eventos vocalizados del Journal

El motor de reglas reacciona automáticamente a estos eventos con frases variadas en personaje. Throttle por tipo para evitar spam.

| Evento del Journal | Ejemplo de respuesta                                          |
|--------------------|---------------------------------------------------------------|
| `FSDJump`          | "Salto completado. El sistema Diaguandri está en los sensores." |
| `StartJump`        | "Iniciando salto hacia Sol, Comandante."                      |
| `SupercruiseEntry` | "Entrando en supercrucero, Comandante."                       |
| `SupercruiseExit`  | "Saliendo de supercrucero en Mars."                           |
| `Docked`           | "Atraque completado en Abraham Lincoln."                      |
| `Undocked`         | "Despegue de Abraham Lincoln ejecutado, Comandante."          |
| `UnderAttack`      | "Alerta. Estamos bajo ataque, Comandante." *(throttle 8 s)*   |
| `ShieldsUp`        | "Escudos restaurados, Comandante."                            |
| `HullDamage`       | "Daños en el casco detectados."                               |
| `FuelScoop`        | "Recolectando combustible estelar." *(throttle 6 s)*          |
| `Touchdown`        | "Toma de contacto realizada."                                 |
| `Liftoff`          | "Despegando de superficie."                                   |
| `LaunchSRV` / `DockSRV` | "Vehículo de superficie desplegado / recuperado."        |
| `MissionAccepted` / `MissionCompleted` | "Misión aceptada / completada con éxito."     |

> Añadir más eventos es trivial: edita `vera/events.py`, mete una entrada en `RESPUESTAS_EVENTOS` con tus plantillas (puedes usar `{StarSystem}`, `{StationName}`, etc. del JSON del evento).

---

## Diagnóstico y resolución de problemas

### "No se encuentra el archivo `.binds`"

```powershell
python -m vera.diag
```

Te dice si la carpeta `Options\Bindings` existe y qué archivos hay. Si está vacía: abre Elite → Opciones → Controles → **GUARDAR COMO** (crea un preset, no hace falta cambiar nada). Reinicia V.E.R.A.

### Dos voces solapadas

Mata cualquier `python.exe` huérfano que ejecute V.E.R.A.:

```powershell
Get-CimInstance Win32_Process -Filter "Name='python.exe'" |
    Where-Object { $_.CommandLine -match 'vera' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
```

A partir de la versión actual, el mutex global de Windows impide que esto vuelva a pasar.

### "V.E.R.A. se apaga sola al jugar"

Era ESC en el juego. La versión actual requiere **ESC dos veces seguidas en menos de 1 segundo** para apagar; un solo ESC se ignora.

### F8 no captura cuando juego en pantalla completa

Lanza la PowerShell **como Administrador**. La librería `keyboard` necesita privilegios elevados para hooks globales sobre aplicaciones fullscreen en Windows.

### Python 3.14 y wheels

Ya está cubierto: `pygame-ce` y `PyAudioWPatch` tienen wheels nativas para 3.14, así que `pip install -r requirements.txt` no compila nada.

---

## Estructura del proyecto

```
VERA-ED/
├── requirements.txt
├── .env.example
├── .gitignore
├── README.md
├── LICENSE
├── CHANGELOG.md
├── scripts/
│   └── smoke_journal.py     # smoke test del motor de reglas
└── vera/
    ├── __init__.py          # alias pyaudio->pyaudiowpatch, line buffering
    ├── __main__.py          # `python -m vera`
    ├── main.py              # bucle principal
    ├── config.py            # variables de entorno
    ├── bindings.py          # parser de .binds (XML)
    ├── brain.py             # cliente Gemini + manual function calling
    ├── tools.py             # herramienta EDSM (Function Calling)
    ├── ears.py              # STT + push-to-talk + doble-ESC
    ├── voice.py             # TTS edge-tts + reproducción en memoria
    ├── state.py             # ShipState thread-safe
    ├── events.py            # RESPUESTAS_EVENTOS + throttling + update state
    ├── journal.py           # watchdog del Journal
    ├── single_instance.py   # mutex global de Windows
    └── diag.py              # `python -m vera.diag`
```

---

## Roadmap

- [ ] Ejecutar las teclas con `pydirectinput` cuando V.E.R.A. te diga qué tecla pulsar (que las pulse ella).
- [ ] Wake word local (Porcupine / Vosk) para no depender de PTT.
- [ ] Más herramientas: precios de mercado (Inara), distancia entre sistemas (EDSM), planificador de rutas.
- [ ] Más eventos vocalizados: bounty, scan, reward voucher, etc.
- [ ] Resumen vocal de las **últimas N horas de juego** al arrancar V.E.R.A. (a partir del Journal).
- [ ] Modo "silencio" toggleable por voz para misiones de sigilo.
- [ ] Soporte multiplataforma (Linux: reemplazar mutex y `keyboard` por equivalentes).

---

## Licencia

MIT. Ver [LICENSE](LICENSE).

---

## Créditos

- **Frontier Developments** por Elite Dangerous y el Journal documentado.
- **EDSM** ([edsm.net](https://www.edsm.net)) por la API pública de sistemas estelares.
- **Microsoft** por `edge-tts` y la voz neuronal Elvira.
- **Google** por Gemini y el SDK `google-genai`.

V.E.R.A. no está afiliada a Frontier Developments ni a EDSM. *Fly safe, Commander.*

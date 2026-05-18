# V.E.R.A. — Voice Enabled Reactive Assistant

MVP de un asistente de voz local para **Elite Dangerous**. V.E.R.A. te escucha
por micrófono (Push-to-Talk), entiende tu voz en español, razona con
**Gemini 3.1 Flash Lite** (capa gratuita de Google AI Studio) usando como
contexto **tu propio mapeo de teclas** del juego, y te responde con una voz
neuronal vía `edge-tts`.

## Características

- **Contexto real**: lee el archivo `.binds` más reciente de Elite Dangerous y
  pasa el mapeo de teclas como prompt de sistema.
- **Oídos**: `SpeechRecognition` + `recognize_google` en `es-ES`, activado
  por una tecla configurable (**F8** por defecto; evita F12 porque puede
  chocar con Steam Overlay / NVIDIA ShadowPlay).
- **Cerebro**: `google-genai` (paquete moderno de Google) con el modelo
  `gemini-3.1-flash-lite` y un *system prompt* que define la personalidad
  militar-concisa de V.E.R.A.
- **Boca**: `edge-tts` (voz `es-ES-ElviraNeural`) reproducido en memoria con
  `pygame.mixer.music`. **Nunca se escriben archivos de audio en disco.**
- **Una sola instancia**: un mutex de Windows impide que se lancen dos
  V.E.R.A. en paralelo (que sería oír dos voces solapadas).

## Estructura

```
VERA-ED/
├── requirements.txt
├── .env.example
├── README.md
└── vera/
    ├── __init__.py
    ├── __main__.py         # python -m vera
    ├── main.py             # bucle principal
    ├── config.py           # variables de entorno
    ├── bindings.py         # parser del .binds
    ├── brain.py            # cliente Gemini (google-genai)
    ├── ears.py             # STT + push-to-talk
    ├── voice.py            # TTS + reproducción en memoria
    ├── single_instance.py  # mutex global (anti doble instancia)
    └── diag.py             # python -m vera.diag (chequeo de bindings)
```

## Requisitos

- Windows 10/11 (las rutas y `keyboard` están pensados para Windows).
- Python 3.10 o superior.
- Micrófono funcional.
- API key de Google AI Studio (gratuita): <https://aistudio.google.com/app/apikey>.

## Instalación

```powershell
cd C:\Users\wc_br\Desktop\VERA-ED

python -m venv .venv
.\.venv\Scripts\Activate.ps1

pip install -r requirements.txt

copy .env.example .env
notepad .env   # pega tu GEMINI_API_KEY
```

> **Nota sobre `PyAudio`**: en Python 3.11+ hay ruedas oficiales en PyPI y
> debería instalarse sin problemas. Si fallara, instálalo desde
> <https://www.lfd.uci.edu/~gohlke/pythonlibs/#pyaudio>.

> **Nota sobre `keyboard`**: para que el Push-to-Talk funcione mientras
> Elite Dangerous está en primer plano (especialmente en pantalla completa)
> conviene ejecutar el script **como administrador**.

## Ejecución

```powershell
python -m vera
```

Pulsa **F8** para hablar (V.E.R.A. te escuchará hasta que termines la frase) y
pulsa **ESC dos veces seguidas** (en menos de 1 segundo) para apagarla.
La doble pulsación evita apagados accidentales por el ESC que usas dentro de
Elite Dangerous (menú, pausa…).

### Diagnóstico de bindings

Si V.E.R.A. te dice que no encuentra el `.binds`, lanza:

```powershell
python -m vera.diag
```

Te dirá si la carpeta existe, qué archivos hay y cómo generarlos si faltan.
La carpeta `Options\Bindings` **solo aparece cuando guardas un preset
personalizado** de controles desde el menú de Elite Dangerous
(Opciones → Controles → "GUARDAR COMO"). Esto es independiente del launcher
(Epic / Steam / Frontier).

## Configuración avanzada (`.env`)

| Variable            | Valor por defecto             | Descripción                                |
| ------------------- | ----------------------------- | ------------------------------------------ |
| `GEMINI_API_KEY`    | *(obligatorio)*               | API key de Google AI Studio.               |
| `GEMINI_MODEL`      | `gemini-3.1-flash-lite`       | Modelo de Gemini a usar.                   |
| `PTT_KEY`           | `f8`                          | Tecla Push-to-Talk.                        |
| `QUIT_KEY`          | `esc`                         | Tecla de salida.                           |
| `STT_LANGUAGE`      | `es-ES`                       | Idioma del reconocedor de Google.          |
| `TTS_VOICE`         | `es-ES-ElviraNeural`          | Voz neuronal de edge-tts.                  |
| `PHRASE_TIME_LIMIT` | `10`                          | Segundos máximos de captura por turno.     |
| `LISTEN_TIMEOUT`    | `5`                           | Segundos de espera al inicio de la frase.  |
| `ED_BINDINGS_DIR`   | `%LOCALAPPDATA%\...\Bindings` | Sobrescribe la ruta de los `.binds`.       |

## Próximos pasos sugeridos

- Detectar el *preset* activo (`StartPreset.start`) en lugar del más reciente.
- Ejecutar las teclas con `pydirectinput` para que V.E.R.A. accione controles
  por ti.
- Integrar el *journal* de Elite (`Journal.*.log`) como contexto en vivo
  (sistema actual, combustible, daño, etc.).
- Wake-word local (Porcupine / Vosk) en lugar de Push-to-Talk.

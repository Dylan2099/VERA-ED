"""Bucle principal de V.E.R.A."""

from __future__ import annotations

import sys
import traceback

from . import config
from .bindings import load_bindings_context
from .brain import VeraBrain
from .ears import VeraEars
from .events import respuesta_para_evento, update_state_from_event
from .journal import JournalWatcher
from .single_instance import SingleInstance, SingleInstanceError
from .state import ShipState
from .voice import VeraVoice

BANNER = r"""
 __     ________ ____      _
 \ \   / / ____|  _ \    / \
  \ \ / /|  _| | |_) |  / _ \
   \ V / | |___|  _ <  / ___ \
    \_/  |_____|_| \_\/_/   \_\
 Voice Enabled Reactive Assistant
"""


def _run() -> None:
    print(BANNER)

    bindings_text, source = load_bindings_context(config.BINDINGS_DIR)
    if source:
        print(f"[V.E.R.A.] Mapeo cargado desde: {source}")
    else:
        print(
            f"[V.E.R.A.] No se encontro ningun archivo .binds en {config.BINDINGS_DIR}.\n"
            "          Se continuara sin contexto de teclas."
        )

    print("[V.E.R.A.] Configurando enlace con el nucleo de IA...")
    brain = VeraBrain(
        api_key=config.GEMINI_API_KEY,
        model_name=config.GEMINI_MODEL,
        bindings_context=bindings_text,
    )

    print("[V.E.R.A.] Calibrando microfono (1 segundo de silencio)...")
    ears = VeraEars(
        language=config.STT_LANGUAGE,
        phrase_time_limit=config.PHRASE_TIME_LIMIT,
        listen_timeout=config.LISTEN_TIMEOUT,
    )

    print("[V.E.R.A.] Inicializando sintetizador de voz...")
    voice = VeraVoice(voice=config.TTS_VOICE)

    state = ShipState()

    def on_journal_event(event_data: dict) -> None:
        update_state_from_event(state, event_data)
        phrase = respuesta_para_evento(event_data)
        if phrase:
            print(f"[Journal] {event_data.get('event')} -> {phrase}")
            voice.speak(phrase)

    print("[V.E.R.A.] Conectando con el Journal de Elite Dangerous...")
    journal = JournalWatcher(config.JOURNAL_DIR, on_journal_event)
    journal.start()

    print(
        f"[V.E.R.A.] Sistemas en linea. Pulsa '{config.PTT_KEY.upper()}' para hablar "
        f"y '{config.QUIT_KEY.upper()}' DOS veces seguidas para apagar."
    )
    voice.speak("Sistemas en linea. A sus ordenes, Comandante.")

    try:
        while True:
            trigger = ears.wait_for_trigger(config.PTT_KEY, config.QUIT_KEY)
            if trigger == "quit":
                print("[V.E.R.A.] Apagando sistemas.")
                voice.speak("Apagando sistemas. Buen vuelo, Comandante.")
                break

            print("[V.E.R.A.] Escuchando...")
            user_text = ears.listen()
            if not user_text:
                print("[V.E.R.A.] No te he entendido, Comandante.")
                voice.speak("Repita, Comandante. No le he recibido.")
                continue

            print(f"[Comandante] {user_text}")

            try:
                reply = brain.ask(
                    user_text,
                    state_context=state.format_for_prompt(),
                )
            except Exception as exc:
                print(f"[V.E.R.A.] Error de Gemini: {exc}")
                voice.speak("Fallo en el enlace con el nucleo de IA, Comandante.")
                continue

            if not reply:
                voice.speak("Sin respuesta del nucleo de IA, Comandante.")
                continue

            print(f"[V.E.R.A.] {reply}")
            voice.speak(reply)
    except KeyboardInterrupt:
        print("\n[V.E.R.A.] Interrupcion manual.")
    finally:
        journal.stop()
        voice.shutdown()


def main() -> None:
    try:
        with SingleInstance("vera"):
            _run()
    except SingleInstanceError as exc:
        print(f"\n[V.E.R.A.] {exc}", file=sys.stderr)
        sys.exit(3)
    except RuntimeError as exc:
        print(f"\n[V.E.R.A.] ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
    except Exception:
        print("\n[V.E.R.A.] Fallo critico no controlado:", file=sys.stderr)
        traceback.print_exc()
        sys.exit(2)


if __name__ == "__main__":
    main()

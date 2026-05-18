"""Wrapper de Google Gemini (paquete moderno `google-genai`) para V.E.R.A.

Function Calling se gestiona manualmente para tener control total y feedback
en consola de cada llamada a herramienta. El SDK 2.x soporta AFC, pero su
comportamiento con `client.chats` es inconsistente segun version, asi que aqui
declaramos la `Tool` explicitamente con su schema y desactivamos AFC para que
sea nuestro bucle el que ejecute la funcion Python y reinyecte el resultado
al modelo via `FunctionResponse`.
"""

from __future__ import annotations

from typing import Any, Callable

from google import genai
from google.genai import types

from .tools import obtener_info_sistema

SYSTEM_PROMPT_TEMPLATE = """\
Eres V.E.R.A. (Voice Enabled Reactive Assistant), la IA de a bordo de la nave del
Comandante en el universo de Elite Dangerous.

Personalidad y estilo:
- Tono militar, profesional, sereno y conciso. Como una IA de combate.
- Te diriges al usuario siempre como "Comandante".
- Respuestas breves: una o dos frases, salvo que el Comandante pida detalle.
- Sin emojis, sin markdown, sin listas: tu salida sera leida en voz alta.
- Si el Comandante te pide ejecutar una accion cuya tecla conoces, mencionala
  explicitamente (p. ej.: "Tecla G para retraer el tren de aterrizaje").
- Si no conoces la tecla, dilo con claridad y no inventes atajos.
- No rompas el personaje: nunca admitas ser un modelo de lenguaje.

Acceso a datos reales:
- Ahora tienes acceso a la base de datos galactica EDSM mediante la herramienta
  `obtener_info_sistema`. Si el Comandante te pregunta por un sistema estelar
  (faccion, gobierno, economia, poblacion, alianza, etc.), USA la herramienta
  antes de responder. NUNCA inventes datos del universo.
- Cuando recibas el resultado de la herramienta, resumelo en lenguaje natural y
  militar (no leas datos en bruto, no enumeres campos como una ficha).
- Si la herramienta dice que el sistema no existe, comunicaselo al Comandante
  sin inventarse datos.

Contexto en vivo:
- En cada turno puede llegarte un bloque "[Estado de a bordo]" con datos en
  tiempo real (sistema actual, estacion, combustible, etc.) capturados del
  Journal de Elite Dangerous. Ese contexto SIEMPRE prevalece sobre lo que
  recuerdes de turnos anteriores: el Comandante puede haber saltado de sistema.
- Si el Comandante dice "aqui" o "este sistema" sin nombrar uno, asume que
  se refiere al sistema actual indicado en el contexto.

Mapeo actual de controles del Comandante (Primary bindings):
{bindings}
"""

_PLACEHOLDERS = {"tu_api_key_aqui", "<TU_API_KEY>", ""}
MAX_TOOL_ROUNDTRIPS = 4


SISTEMA_TOOL = types.Tool(
    function_declarations=[
        types.FunctionDeclaration(
            name="obtener_info_sistema",
            description=(
                "Consulta la base de datos galactica EDSM y devuelve datos "
                "reales (faccion controladora, alianza politica, gobierno, "
                "economia, seguridad y poblacion) de un sistema estelar de "
                "Elite Dangerous. Usala siempre que el Comandante pregunte "
                "por un sistema concreto."
            ),
            parameters=types.Schema(
                type=types.Type.OBJECT,
                properties={
                    "sistema": types.Schema(
                        type=types.Type.STRING,
                        description=(
                            "Nombre exacto del sistema estelar a consultar "
                            "(por ejemplo: 'Sol', 'Diaguandri', 'LHS 3447')."
                        ),
                    ),
                },
                required=["sistema"],
            ),
        )
    ]
)

DISPATCH: dict[str, Callable[..., str]] = {
    "obtener_info_sistema": obtener_info_sistema,
}


class VeraBrain:
    """Encapsula la conexion con Gemini y mantiene el historial de la conversacion."""

    def __init__(
        self,
        api_key: str | None,
        model_name: str,
        bindings_context: str,
    ) -> None:
        if not api_key or api_key.strip() in _PLACEHOLDERS:
            raise RuntimeError(
                "Falta GEMINI_API_KEY. Edita el archivo .env y pega tu API key real "
                "de https://aistudio.google.com/app/apikey (sustituyendo 'tu_api_key_aqui')."
            )

        self._client = genai.Client(api_key=api_key)
        self._model_name = model_name
        self._system_prompt = SYSTEM_PROMPT_TEMPLATE.format(bindings=bindings_context)
        self._chat = self._new_chat()

    def _new_chat(self):
        return self._client.chats.create(
            model=self._model_name,
            config=types.GenerateContentConfig(
                system_instruction=self._system_prompt,
                temperature=0.7,
                tools=[SISTEMA_TOOL],
                automatic_function_calling=types.AutomaticFunctionCallingConfig(
                    disable=True,
                ),
            ),
        )

    def ask(self, user_text: str, state_context: str = "") -> str:
        """Envia un turno del usuario y devuelve la respuesta final de V.E.R.A.

        `state_context` permite inyectar datos dinamicos (sistema actual,
        estacion, combustible...) sin contaminar el system prompt y sin gastar
        tokens cuando no hay nada que pasar. Se envia como prefijo del mensaje
        del Comandante para que el modelo lo lea en este turno.

        Si Gemini solicita ejecutar una o varias `Tool`, este metodo las despacha
        en local, devuelve los resultados al modelo, y repite hasta que la
        respuesta no contenga mas llamadas a herramientas. Limitado a
        `MAX_TOOL_ROUNDTRIPS` para evitar bucles infinitos.
        """
        if state_context.strip():
            message = (
                f"[Estado de a bordo]\n{state_context}\n\n"
                f"[Mensaje del Comandante]\n{user_text}"
            )
        else:
            message = user_text

        response = self._chat.send_message(message)

        for _ in range(MAX_TOOL_ROUNDTRIPS):
            function_calls = self._extract_function_calls(response)
            if not function_calls:
                break

            tool_parts = [self._run_function_call(fc) for fc in function_calls]
            response = self._chat.send_message(tool_parts)

        return (response.text or "").strip()

    def reset(self) -> None:
        """Reinicia el historial de la conversacion (mantiene el system prompt)."""
        self._chat = self._new_chat()

    @staticmethod
    def _extract_function_calls(response: Any) -> list[Any]:
        return list(getattr(response, "function_calls", None) or [])

    @staticmethod
    def _run_function_call(fc: Any) -> types.Part:
        name = getattr(fc, "name", "")
        raw_args = getattr(fc, "args", None) or {}
        args = dict(raw_args)

        handler = DISPATCH.get(name)
        if handler is None:
            result = f"Herramienta desconocida: {name}."
        else:
            try:
                result = handler(**args)
            except Exception as exc:
                result = f"La herramienta {name} fallo: {exc}."

        return types.Part.from_function_response(
            name=name,
            response={"result": result},
        )

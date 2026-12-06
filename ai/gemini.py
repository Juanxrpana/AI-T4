"""Implementación con Gemini: tool calling + salida estructurada.

Optimizaciones de tokens aplicadas:
- thinking_budget=0: Gemini no razona internamente (no lo necesitamos).
- Catálogo inyectado al system prompt: ahorra una vuelta de tool calling.
- max_output_tokens: acota respuestas largas innecesarias.

Resiliencia:
- Si el modelo principal responde 503/429 (alta demanda/cuota) o tarda
  demasiado, se reintenta con los modelos de `MODELOS_FALLBACK`. Esto evita
  que una demo se caiga por un pico de demanda de Google.
"""

import asyncio
import logging
from pathlib import Path

from google import genai
from google.genai import errors as genai_errors
from google.genai import types

from ai.base import ProveedorIA
from ai import traza
from ai.comun import (
    construir_accion as _construir_accion_comun,
    limpiar_json as _limpiar_json_comun,
    system_prompt as _system_prompt_comun,
    validar_respuesta as _validar_respuesta_comun,
)
from ai.schemas import RespuestaOrientacion
from config import settings
from tools import TOOLS
import tools.php_client as php_client

logger = logging.getLogger("asistente.gemini")


class ProveedorGemini(ProveedorIA):
    def __init__(self):
        # La API exige un deadline mínimo de 10 s. Usamos ese piso para evitar
        # el 400 "Manually set deadline is too short".
        self.timeout_modelo = max(10.0, float(settings.IA_TIMEOUT_MODELO))

        # Sin reintentos internos del SDK: si un modelo da 503, pasamos rápido
        # al siguiente en vez de esperar varios segundos por cada intento.
        self.client = genai.Client(
            api_key=settings.GEMINI_API_KEY,
            http_options=types.HttpOptions(
                timeout=int(self.timeout_modelo * 1000),
                
            ),
        )
        self.modelo = settings.MODELO_GEMINI
        self.modelo_actual = self.modelo
        self.modelos = self._lista_modelos()
        self.guia = Path("guia.md").read_text(encoding="utf-8")
        self.max_iteraciones = 4  # antes 6, con menos tools 4 basta

    @property
    def nombre_modelo(self) -> str:
        return f"gemini:{self.modelo_actual}"

    def _lista_modelos(self) -> list[str]:
        """Modelo principal + fallbacks configurados, sin duplicados."""
        modelos = [self.modelo]
        for nombre in settings.MODELOS_FALLBACK.split(","):
            nombre = nombre.strip()
            if nombre and nombre not in modelos:
                modelos.append(nombre)
        return modelos

    async def precargar_catalogo(self) -> None:
        """Carga el catálogo de especialidades al arrancar la API.

        Se llama una sola vez desde el startup de FastAPI. A partir de
        ahí el caché se refresca solo cada 10 minutos.
        """
        await php_client.get_catalogo_especialidades()

    def _system_prompt(self) -> str:
        """Misma guía y reglas de seguridad que los proveedores OpenAI."""
        return _system_prompt_comun(self.guia)

    def _config(self) -> types.GenerateContentConfig:
        return types.GenerateContentConfig(
            system_instruction=self._system_prompt(),
            temperature=0.3,
            max_output_tokens=1000,
            tools=TOOLS,
            thinking_config=types.ThinkingConfig(thinking_budget=0),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(
                disable=True,
            ),
        )

    def _construir_accion(self, r: RespuestaOrientacion) -> dict:
        """Añade el botón de acción. NO lo decide Gemini, lo decide FastAPI."""
        return _construir_accion_comun(r)

    async def _ejecutar_tool(self, fc: types.FunctionCall) -> dict:
        fn = next((t for t in TOOLS if t.__name__ == fc.name), None)
        if fn is None:
            return {"error": f"Tool '{fc.name}' no permitida"}
        traza.registrar(fc.name)
        try:
            return await fn(**(dict(fc.args) if fc.args else {}))
        except Exception as e:
            return {"error": str(e)}

    async def orientar(
        self,
        consulta: str,
        historial: list[dict] | None = None,
    ) -> dict:
        traza.iniciar()
        # Reintento perezoso: si el arranque no pudo cargar el catálogo
        # (PHP estaba caído), se vuelve a intentar antes de construir el prompt.
        if not php_client.get_catalogo_cache_sincrono():
            try:
                await php_client.get_catalogo_especialidades()
            except Exception:
                logger.warning("No se pudo refrescar el catálogo de especialidades")

        contenido: list[types.Content] = []
        if historial:
            contenido = [
                types.Content(
                    role=m["role"],
                    parts=[types.Part.from_text(text=m["text"])],
                )
                for m in historial
            ]

        ultimo_error: Exception | None = None
        for modelo in self.modelos:
            self.modelo_actual = modelo
            try:
                return await asyncio.wait_for(
                    self._con_modelo(modelo, consulta, contenido),
                    timeout=self.timeout_modelo,
                )
            except genai_errors.APIError as e:
                # 503 (alta demanda), 429 (cuota) u otros errores del servicio.
                logger.warning("Modelo %s falló (%s); probando el siguiente", modelo, e)
                ultimo_error = e
            except asyncio.TimeoutError as e:
                logger.warning("Modelo %s excedió %.1fs; probando el siguiente",
                               modelo, self.timeout_modelo)
                ultimo_error = e
            except Exception as e:
                logger.exception("Error inesperado con el modelo %s", modelo)
                ultimo_error = e

        raise RuntimeError(f"Ningún modelo de IA respondió: {ultimo_error}")

    async def _con_modelo(
        self,
        modelo: str,
        consulta: str,
        historial: list[types.Content],
    ) -> dict:
        chat = self.client.aio.chats.create(
            model=modelo,
            config=self._config(),
            history=historial or None,
        )

        response = await chat.send_message(consulta)

        iteraciones = 0
        while response.function_calls and iteraciones < self.max_iteraciones:
            partes = []
            for fc in response.function_calls:
                logger.info("tool: %s(%s)", fc.name, dict(fc.args) if fc.args else {})
                resultado = await self._ejecutar_tool(fc)
                logger.debug("tool %s -> %s", fc.name, resultado)
                partes.append(
                    types.Part.from_function_response(
                        name=fc.name, response={"result": resultado}
                    )
                )
            response = await chat.send_message(partes)
            iteraciones += 1

        texto = self._limpiar_json(response.text or "{}")
        try:
            respuesta = RespuestaOrientacion.model_validate_json(texto)
        except Exception:
            # El texto crudo queda en el log del servidor, nunca en la respuesta.
            logger.warning("Respuesta de Gemini no parseable: %.200s", texto)
            respuesta = RespuestaOrientacion(
                tipo_respuesta="derivar",
                mensaje="No pude generar una orientación clara. Consulte el caso con un médico.",
                observacion="",
            )

        respuesta = _validar_respuesta_comun(respuesta)

        return {
            **respuesta.model_dump(),
            "accion_sugerida": self._construir_accion(respuesta),
        }

    @staticmethod
    def _limpiar_json(texto: str) -> str:
        return _limpiar_json_comun(texto)

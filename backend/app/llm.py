import logging
import re

import httpx

from .config import Settings
from .prompt import SYSTEM_PROMPT, diet_prompt
from .schemas import DietResult

log = logging.getLogger(__name__)


class LLMError(Exception):
    pass


def _schema() -> dict:
    fields = DietResult.model_fields
    types = {name: {"type": "string" if f.annotation is str else "integer"} for name, f in fields.items()}
    return {"type": "object", "properties": types, "required": list(types), "additionalProperties": False}


def generate_diet(settings: Settings, patient) -> DietResult:
    payload = {
        "model": settings.llm_model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": diet_prompt(patient)},
        ],
        "response_format": {
            "type": "json_schema",
            "json_schema": {"name": "diet_plan", "strict": True, "schema": _schema()},
        },
    }
    try:
        response = httpx.post(
            settings.llm_api_url.rstrip("/") + "/chat/completions",
            json=payload,
            headers={"Authorization": f"Bearer {settings.llm_api_key}"},
            timeout=settings.llm_timeout_seconds,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"].strip()
        content = re.sub(r"^```(?:json)?|```$", "", content)
        return DietResult.model_validate_json(content)
    except httpx.HTTPError as error:
        log.warning("Falha ao chamar a IA: %s", error)
        raise LLMError("Não foi possível falar com o serviço de IA. A dieta não foi salva.") from error
    except (ValueError, KeyError, IndexError, TypeError, AttributeError) as error:
        # Não registra o conteúdo: pode conter dados de saúde
        log.warning("Resposta inválida da IA (%s)", type(error).__name__)
        raise LLMError("A IA retornou uma resposta inválida. A dieta não foi salva.") from error

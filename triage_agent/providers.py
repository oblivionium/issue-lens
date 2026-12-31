"""Inference adapters. Model output is treated as untrusted and validated downstream."""

from __future__ import annotations

import json
from typing import Any

from openai import OpenAI

from triage_agent.settings import Settings


class ProviderUnavailable(RuntimeError):
    pass


def generate(prompt: dict[str, Any], settings: Settings) -> tuple[str, str]:
    provider = settings.model_provider.casefold().strip()
    if settings.nebius_api_key and settings.nebius_model:
        client = OpenAI(
            api_key=settings.nebius_api_key,
            base_url=settings.nebius_base_url,
            timeout=45,
            max_retries=1,
        )
        response = client.chat.completions.create(
            model=settings.nebius_model,
            temperature=0,
            max_tokens=1100,
            messages=[
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": json.dumps(prompt["input"], ensure_ascii=False)},
            ],
        )
        return response.choices[0].message.content or "", f"nebius:{settings.nebius_model}"

    if provider == "zerogpu":
        try:
            from triage_agent.zerogpu_model import generate_json

            content = generate_json(prompt["system"], json.dumps(prompt["input"], ensure_ascii=False))
            return content, f"huggingface-zerogpu:{settings.model_id}"
        except Exception as error:
            raise ProviderUnavailable(f"Hugging Face ZeroGPU inference failed: {type(error).__name__}") from error

    if provider == "mock":
        raise ProviderUnavailable("No model provider selected; deterministic review mode is active.")

    raise ProviderUnavailable(f"Unknown model provider '{settings.model_provider}'.")

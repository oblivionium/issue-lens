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

    if provider in {"openrouter", "cloud"}:
        if not settings.cloud_api_key:
            raise ProviderUnavailable("Set CLOUD_API_KEY to use the configured OpenAI-compatible cloud model.")
        client = OpenAI(
            api_key=settings.cloud_api_key,
            base_url=settings.cloud_base_url,
            timeout=45,
            max_retries=1,
        )
        response = client.chat.completions.create(
            model=settings.cloud_model,
            temperature=0,
            max_tokens=1100,
            messages=[
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": json.dumps(prompt["input"], ensure_ascii=False)},
            ],
        )
        return response.choices[0].message.content or "", f"cloud:{settings.cloud_model}"

    if provider in {"ollama", "local"}:
        client = OpenAI(
            api_key="ollama",
            base_url=settings.local_base_url,
            timeout=90,
            max_retries=0,
        )
        response = client.chat.completions.create(
            model=settings.local_model,
            temperature=0,
            max_tokens=1100,
            messages=[
                {"role": "system", "content": prompt["system"]},
                {"role": "user", "content": json.dumps(prompt["input"], ensure_ascii=False)},
            ],
        )
        return response.choices[0].message.content or "", f"ollama:{settings.local_model}"

    if provider == "mock":
        raise ProviderUnavailable("No model provider selected; deterministic review mode is active.")

    raise ProviderUnavailable(f"Unknown model provider '{settings.model_provider}'.")

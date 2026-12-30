"""Shared Groq API client for HydroSathi.

Centralizes API-key loading (environment variable, .env file, Streamlit
secrets) and a single chat-completion helper used by both the LLM chat
interface and the translation fallback.
"""

import os
from typing import Optional

import requests

GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"


def load_groq_api_key() -> Optional[str]:
    """Load the Groq API key from the environment, .env file, or Streamlit secrets."""
    key = os.environ.get("GROQ_API_KEY", "").strip().strip('"').strip("'")
    if key:
        return key

    env_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".env")
    try:
        if os.path.exists(env_path):
            with open(env_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line.startswith("GROQ_API_KEY"):
                        value = line.split("=", 1)[1].strip().strip('"').strip("'")
                        if value:
                            return value
    except Exception:
        pass

    try:
        import streamlit as st
        secret = st.secrets.get("GROQ_API_KEY")
        if secret:
            return str(secret).strip()
    except Exception:
        pass

    return None


def groq_available() -> bool:
    """True if a Groq API key is configured."""
    return bool(load_groq_api_key())


def groq_chat(
    prompt: str,
    system: str = "",
    model: str = "openai/gpt-oss-120b",
    max_tokens: int = 700,
    temperature: float = 0.7,
    timeout: int = 60,
) -> Optional[str]:
    """Run a chat completion against Groq. Returns text, or None on any failure."""
    api_key = load_groq_api_key()
    if not api_key:
        return None

    messages = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})

    try:
        response = requests.post(
            GROQ_API_URL,
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "model": model,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=timeout,
        )
    except Exception:
        return None

    if response.status_code != 200:
        return None
    try:
        content = response.json()["choices"][0]["message"]["content"]
        return content.strip() if content else None
    except Exception:
        return None

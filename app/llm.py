"""Generación de la respuesta con un LLM configurable. Si no hay LLM disponible, la API responde en modo
extractivo (muestra los fragmentos recuperados) para que la demo nunca falle."""
from app import config


def generar(prompt: str) -> tuple[str, str]:
    """Devuelve (texto, modelo_usado). Lanza excepción si el proveedor falla."""
    proveedor = config.LLM_PROVIDER
    if proveedor == "gemini":
        if not config.GEMINI_API_KEY:
            raise RuntimeError("Falta GEMINI_API_KEY")
        from google import genai
        cliente = genai.Client(api_key=config.GEMINI_API_KEY)
        r = cliente.models.generate_content(model=config.GEMINI_MODEL, contents=prompt)
        return r.text, config.GEMINI_MODEL
    if proveedor == "openai":
        from openai import OpenAI
        r = OpenAI(api_key=config.OPENAI_API_KEY).chat.completions.create(
            model=config.OPENAI_MODEL, messages=[{"role": "user", "content": prompt}], temperature=0.2)
        return r.choices[0].message.content, config.OPENAI_MODEL
    if proveedor == "ollama":
        import httpx
        r = httpx.post(f"{config.OLLAMA_URL}/api/generate",
                       json={"model": config.OLLAMA_MODEL, "prompt": prompt, "stream": False}, timeout=180)
        r.raise_for_status()
        return r.json()["response"], config.OLLAMA_MODEL
    raise RuntimeError("LLM desactivado (LLM_PROVIDER=ninguno)")

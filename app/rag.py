"""RAG: recupera fragmentos con $vectorSearch, arma el contexto y genera un diagnóstico sugerido."""
import time

from app import config, llm
from app.db import get_db
from app.search import buscar_chunks, registrar_consulta

PROMPT = """Eres un asistente de soporte técnico. Responde en español usando SOLO el contexto.
Si el contexto no alcanza para responder, dilo claramente.

Estructura la respuesta así:
1. Causa probable
2. Pasos recomendados (lista numerada)
3. Casos o documentos relacionados

Cita las fuentes con su número entre corchetes, por ejemplo [1] o [2].

CONTEXTO:
{contexto}

PREGUNTA DEL TÉCNICO: {pregunta}
"""


def construir_contexto(chunks: list[dict]) -> str:
    partes = []
    for i, c in enumerate(chunks, start=1):
        d = c["documento"]
        partes.append(f"[{i}] {d['codigo']} — {d['titulo']} ({d['tipo_documento']}):\n{c['chunk_texto']}")
    return "\n\n".join(partes)


def respuesta_extractiva(chunks: list[dict]) -> str:
    if not chunks:
        return "No se encontraron documentos relacionados con la consulta."
    lineas = ["Respuesta extractiva (sin LLM). Fragmentos más relevantes:"]
    for i, c in enumerate(chunks[:3], start=1):
        lineas.append(f"[{i}] {c['documento']['titulo']}: {c['chunk_texto'][:350]}...")
    return "\n".join(lineas)


def responder(pregunta: str, k: int = 5, estrategia: str | None = None, filtros: dict | None = None, usuario_id=None) -> dict:
    t0 = time.time()
    estrategia = estrategia or config.ESTRATEGIA_POR_DEFECTO
    chunks = buscar_chunks(pregunta, k, estrategia, filtros)
    try:
        texto, modelo = llm.generar(PROMPT.format(contexto=construir_contexto(chunks), pregunta=pregunta)) if chunks else (respuesta_extractiva(chunks), "ninguno")
    except Exception as e:  # noqa: BLE001
        texto, modelo = respuesta_extractiva(chunks) + f"\n\n(LLM no disponible: {str(e)[:120]})", "extractivo"
    latencia = (time.time() - t0) * 1000
    consulta_id = registrar_consulta(pregunta, "rag", chunks, usuario_id, estrategia, filtros, k, texto, modelo, latencia)
    # evidencias visuales: imágenes asociadas a los documentos recuperados
    doc_ids = list({c["doc_id"] for c in chunks})
    imagenes = list(get_db().imagenes.find({"doc_id": {"$in": doc_ids}}, {"embedding": 0}).limit(6))
    return {"consulta_id": consulta_id, "respuesta": texto, "modelo_llm": modelo, "estrategia_chunking": estrategia,
            "latencia_ms": round(latencia), "fuentes": chunks, "imagenes": imagenes}

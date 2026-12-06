"""Las tres estrategias de chunking del experimento.

- fixed-size:      ventanas de N tokens (tokenizador del modelo de embeddings) con solapamiento.
- sentence-aware:  grupos de hasta 5 oraciones completas con 1 oración de solapamiento.
- semantic:        se corta cuando la similitud coseno entre oraciones consecutivas baja del umbral
                   (con un mínimo y un máximo de tokens por fragmento).
"""
import re
from typing import Callable

import numpy as np

from app import config

# Corta después de . ! ? cuando sigue una mayúscula, un signo de apertura o un número de paso "2)".
_SPLIT = re.compile(r"(?<=[.!?])\s+(?=[A-ZÁÉÍÓÚÑ¿¡\"'\d])")
_SOLO_NUMERO = re.compile(r"^\d+[.)]$")


def dividir_oraciones(texto: str) -> list[str]:
    oraciones = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if not linea:
            continue
        partes = [o.strip() for o in _SPLIT.split(linea) if o.strip()]
        # une los números de una lista ("1." + "Apagar el equipo") con el texto que les sigue
        for parte in partes:
            if oraciones and _SOLO_NUMERO.match(oraciones[-1]):
                oraciones[-1] = f"{oraciones[-1]} {parte}"
            else:
                oraciones.append(parte)
    return oraciones


def _contador_tokens(tok) -> Callable[[str], int]:
    if tok is None:
        return lambda t: len(t.split())
    return lambda t: len(tok.encode(t, add_special_tokens=False))


def chunk_fixed_size(texto: str, tok=None, size: int = None, overlap: int = None) -> list[str]:
    size = size or config.FIXED_SIZE_TOKENS
    overlap = config.FIXED_OVERLAP_TOKENS if overlap is None else overlap
    paso = size - overlap
    if tok is None:  # respaldo para pruebas sin el modelo: palabras en lugar de tokens
        palabras = texto.split()
        return [" ".join(palabras[i:i + size]) for i in range(0, max(len(palabras) - overlap, 1), paso)]
    ids = tok.encode(texto, add_special_tokens=False)
    chunks = []
    for i in range(0, max(len(ids) - overlap, 1), paso):
        chunks.append(tok.decode(ids[i:i + size], skip_special_tokens=True).strip())
    return [c for c in chunks if c]


def chunk_sentence_aware(texto: str, max_oraciones: int = None, overlap: int = None) -> list[str]:
    max_oraciones = max_oraciones or config.SENTENCE_MAX
    overlap = config.SENTENCE_OVERLAP if overlap is None else overlap
    oraciones = dividir_oraciones(texto)
    paso = max_oraciones - overlap
    chunks = []
    for i in range(0, len(oraciones), paso):
        grupo = oraciones[i:i + max_oraciones]
        chunks.append(" ".join(grupo))
        if i + max_oraciones >= len(oraciones):
            break
    return chunks


def chunk_semantic(texto: str, embed_fn: Callable[[list[str]], list[list[float]]], tok=None,
                   umbral: float = None, max_tokens: int = None, min_tokens: int = None) -> list[str]:
    umbral = config.SEMANTIC_THRESHOLD if umbral is None else umbral
    max_tokens = max_tokens or config.SEMANTIC_MAX_TOKENS
    min_tokens = config.SEMANTIC_MIN_TOKENS if min_tokens is None else min_tokens
    contar = _contador_tokens(tok)
    oraciones = dividir_oraciones(texto)
    if len(oraciones) <= 1:
        return oraciones
    vecs = np.array(embed_fn(oraciones))
    vecs = vecs / np.linalg.norm(vecs, axis=1, keepdims=True)
    chunks, actual, tokens_actual = [], [oraciones[0]], contar(oraciones[0])
    for i in range(1, len(oraciones)):
        similitud = float(vecs[i - 1] @ vecs[i])
        t = contar(oraciones[i])
        # se corta si cambia el tema (similitud baja) y el fragmento ya tiene un tamaño mínimo,
        # o si agregar la oración superaría el máximo de tokens
        if (similitud < umbral and tokens_actual >= min_tokens) or tokens_actual + t > max_tokens:
            chunks.append(" ".join(actual))
            actual, tokens_actual = [], 0
        actual.append(oraciones[i])
        tokens_actual += t
    chunks.append(" ".join(actual))
    return chunks


def hacer_chunks(texto: str, estrategia: str) -> list[str]:
    """Punto de entrada usado por la ingesta y la API (usa los modelos reales)."""
    from app import embeddings
    if estrategia == "fixed-size":
        return chunk_fixed_size(texto, embeddings.tokenizer())
    if estrategia == "sentence-aware":
        return chunk_sentence_aware(texto)
    if estrategia == "semantic":
        return chunk_semantic(texto, embeddings.embed_passages, embeddings.tokenizer())
    raise ValueError(f"Estrategia desconocida: {estrategia}")

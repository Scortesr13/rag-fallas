"""Construcción de chunks: divide el texto, calcula embeddings y copia en cada chunk los
metadatos por los que se filtra en $vectorSearch (tipo de equipo, marca, categoría, fecha...)."""
from datetime import datetime, timezone

from app import config
from app.chunking import hacer_chunks


def parse_fecha(valor) -> datetime:
    if isinstance(valor, datetime):
        return valor
    return datetime.fromisoformat(valor.replace("Z", "+00:00"))


def campos_filtro(doc: dict) -> dict:
    """Metadatos que se desnormalizan del documento al chunk."""
    m = doc["metadatos"]
    return {
        "idioma": doc["idioma"],
        "tipo_documento": doc["tipo_documento"],
        "tipo_equipo": m["tipo_equipo"],
        "categoria": m["categoria"],
        "marca": m["marca"],
        "fecha": doc["fecha"],
    }


def construir_chunks(docs: list[dict], estrategia: str, embed_fn=None, chunk_fn=None, contar_tokens=None) -> list[dict]:
    """Devuelve los chunks de una lista de documentos (que ya tienen _id) para una estrategia."""
    from app import embeddings
    embed_fn = embed_fn or embeddings.embed_passages
    chunk_fn = chunk_fn or hacer_chunks
    if contar_tokens is None:
        tok = embeddings.tokenizer()
        contar_tokens = lambda t: len(tok.encode(t, add_special_tokens=False))  # noqa: E731
    pendientes = []
    for doc in docs:
        for i, texto in enumerate(chunk_fn(doc["contenido_texto"], estrategia)):
            pendientes.append({
                "doc_id": doc["_id"],
                "chunk_index": i,
                "estrategia_chunking": estrategia,
                "chunk_texto": texto,
                "num_tokens": contar_tokens(texto),
                "modelo": config.TEXT_MODEL,
                **campos_filtro(doc),
                "fecha_ingesta": datetime.now(timezone.utc),
            })
    vectores = embed_fn([c["chunk_texto"] for c in pendientes]) if pendientes else []
    for c, v in zip(pendientes, vectores):
        c["embedding"] = v
    return pendientes

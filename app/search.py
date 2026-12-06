"""Búsquedas: vectorial ($vectorSearch), texto completo ($text), híbrida (RRF) e imágenes (CLIP)."""
from datetime import datetime, timezone

from bson import ObjectId

from app import config, embeddings
from app.db import get_db

PROYECCION_DOC = {"codigo": 1, "titulo": 1, "tipo_documento": 1, "metadatos": 1, "estado": 1, "fecha": 1}


def filtro_vectorial(filtros: dict | None, estrategia: str | None = None) -> dict | None:
    """Traduce los filtros de la API al filtro de $vectorSearch (campos declarados como 'filter' en el índice)."""
    filtros = filtros or {}
    condiciones = []
    if estrategia:
        condiciones.append({"estrategia_chunking": estrategia})
    for campo in ["tipo_equipo", "marca", "categoria", "tipo_documento", "idioma"]:
        valor = filtros.get(campo)
        if valor:
            condiciones.append({campo: {"$in": valor}} if isinstance(valor, list) else {campo: valor})
    rango = {}
    if filtros.get("fecha_desde"):
        rango["$gte"] = _fecha(filtros["fecha_desde"])
    if filtros.get("fecha_hasta"):
        rango["$lte"] = _fecha(filtros["fecha_hasta"])
    if rango:
        condiciones.append({"fecha": rango})
    if not condiciones:
        return None
    return condiciones[0] if len(condiciones) == 1 else {"$and": condiciones}


def _fecha(valor) -> datetime:
    if isinstance(valor, datetime):
        return valor
    return datetime.fromisoformat(str(valor)).replace(tzinfo=timezone.utc)


def pipeline_chunks(vector: list[float], k: int, estrategia: str | None, filtros: dict | None) -> list[dict]:
    etapa = {
        "index": config.VECTOR_INDEX_CHUNKS,
        "path": "embedding",
        "queryVector": vector,
        "numCandidates": max(k * 20, 100),
        "limit": k,
    }
    filtro = filtro_vectorial(filtros, estrategia)
    if filtro:
        etapa["filter"] = filtro
    return [
        {"$vectorSearch": etapa},
        {"$set": {"score": {"$meta": "vectorSearchScore"}}},
        {"$unset": "embedding"},
        # el $lookup trae solo los campos del documento necesarios para mostrar el resultado
        {"$lookup": {"from": "documentos", "localField": "doc_id", "foreignField": "_id", "as": "documento",
                     "pipeline": [{"$project": PROYECCION_DOC}]}},
        {"$unwind": "$documento"},
    ]


def buscar_chunks(query: str, k: int = 5, estrategia: str | None = None, filtros: dict | None = None) -> list[dict]:
    estrategia = estrategia or config.ESTRATEGIA_POR_DEFECTO
    vector = embeddings.embed_query(query)
    return list(get_db().chunks.aggregate(pipeline_chunks(vector, k, estrategia, filtros)))


def filtro_documentos(filtros: dict | None) -> dict:
    """Mismos filtros, pero sobre la colección documentos (metadatos embebidos)."""
    filtros = filtros or {}
    q = {}
    for campo in ["tipo_equipo", "marca", "categoria"]:
        if filtros.get(campo):
            v = filtros[campo]
            q[f"metadatos.{campo}"] = {"$in": v} if isinstance(v, list) else v
    for campo in ["tipo_documento", "idioma"]:
        if filtros.get(campo):
            q[campo] = filtros[campo]
    rango = {}
    if filtros.get("fecha_desde"):
        rango["$gte"] = _fecha(filtros["fecha_desde"])
    if filtros.get("fecha_hasta"):
        rango["$lte"] = _fecha(filtros["fecha_hasta"])
    if rango:
        q["fecha"] = rango
    return q


def buscar_texto(query: str, k: int = 5, filtros: dict | None = None) -> list[dict]:
    """Búsqueda por palabras exactas con el índice de texto en español (idx_texto)."""
    q = {"$text": {"$search": query, "$language": "spanish"}, **filtro_documentos(filtros)}
    cursor = (get_db().documentos.find(q, {**PROYECCION_DOC, "contenido_texto": 1, "score": {"$meta": "textScore"}})
              .sort([("score", {"$meta": "textScore"})]).limit(k))
    resultados = []
    for d in cursor:
        texto = d.pop("contenido_texto")
        resultados.append({"doc_id": d["_id"], "score": d.pop("score"), "chunk_texto": texto[:400], "documento": d})
    return resultados


def buscar_hibrida(query: str, k: int = 5, estrategia: str | None = None, filtros: dict | None = None) -> list[dict]:
    """Combina vectorial y texto con Reciprocal Rank Fusion a nivel de documento.
    $vectorSearch y $text deben ser la primera etapa de su pipeline, por eso se ejecutan por separado."""
    vectoriales = buscar_chunks(query, k * 3, estrategia, filtros)
    textuales = buscar_texto(query, k * 3, filtros)
    puntajes, mejor = {}, {}
    for lista in (vectoriales, textuales):
        vistos = set()
        for pos, r in enumerate(lista, start=1):
            d = r["doc_id"]
            if d in vistos:
                continue
            vistos.add(d)
            puntajes[d] = puntajes.get(d, 0) + 1 / (60 + pos)
            mejor.setdefault(d, r)
    orden = sorted(puntajes, key=puntajes.get, reverse=True)[:k]
    return [{**mejor[d], "score": puntajes[d], "score_tipo": "rrf"} for d in orden]


def _pipeline_imagenes(vector, k, filtros):
    etapa = {"index": config.VECTOR_INDEX_IMAGENES, "path": "embedding", "queryVector": vector,
             "numCandidates": max(k * 20, 100), "limit": k}
    filtros = filtros or {}
    cond = [{c: filtros[c]} for c in ["tipo_equipo", "categoria"] if filtros.get(c)]
    if cond:
        etapa["filter"] = cond[0] if len(cond) == 1 else {"$and": cond}
    return [
        {"$vectorSearch": etapa},
        {"$set": {"score": {"$meta": "vectorSearchScore"}}},
        {"$unset": "embedding"},
        {"$lookup": {"from": "documentos", "localField": "doc_id", "foreignField": "_id", "as": "documento",
                     "pipeline": [{"$project": PROYECCION_DOC}]}},
        {"$unwind": "$documento"},
    ]


def buscar_imagenes_por_texto(texto: str, k: int = 5, filtros: dict | None = None) -> list[dict]:
    vector = embeddings.embed_text_for_images(texto)
    return list(get_db().imagenes.aggregate(_pipeline_imagenes(vector, k, filtros)))


def buscar_imagenes_por_imagen(contenido: bytes, k: int = 5, filtros: dict | None = None) -> list[dict]:
    vector = embeddings.embed_image_bytes(contenido)
    return list(get_db().imagenes.aggregate(_pipeline_imagenes(vector, k, filtros)))


def registrar_consulta(pregunta: str, tipo: str, resultados: list[dict], usuario_id: ObjectId | None = None,
                       estrategia: str | None = None, filtros: dict | None = None, k: int = 5,
                       respuesta: str | None = None, modelo_llm: str | None = None, latencia_ms: float | None = None) -> ObjectId:
    """Guarda la consulta con el chunk/imagen recuperado y su estrategia, y actualiza el historial acotado del usuario."""
    db = get_db()
    ahora = datetime.now(timezone.utc)
    items = []
    for pos, r in enumerate(resultados, start=1):
        item = {"posicion": pos, "score": float(r["score"])}
        if r.get("doc_id"):
            item["doc_id"] = r["doc_id"]
        if r.get("estrategia_chunking") and r.get("_id"):
            item["chunk_id"] = r["_id"]
        if r.get("ruta_archivo"):
            item["imagen_id"] = r["_id"]
        items.append(item)
    consulta = {"usuario_id": usuario_id, "pregunta": pregunta, "tipo_busqueda": tipo, "estrategia_chunking": estrategia,
                "filtros": filtros or {}, "k": k, "resultados": items, "fecha": ahora}
    if respuesta is not None:
        consulta["respuesta"] = respuesta
        consulta["modelo_llm"] = modelo_llm or ""
    if latencia_ms is not None:
        consulta["latencia_ms"] = float(latencia_ms)
    consulta_id = db.consultas.insert_one(consulta).inserted_id
    if usuario_id:
        # $push con $slice: el arreglo embebido nunca supera las últimas 20 consultas
        db.usuarios.update_one({"_id": usuario_id}, {"$push": {"historial_consultas": {
            "$each": [{"consulta_id": consulta_id, "texto": pregunta, "fecha": ahora}],
            "$slice": -config.HISTORIAL_MAX}}})
    return consulta_id

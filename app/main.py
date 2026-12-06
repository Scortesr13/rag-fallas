"""API REST del sistema RAG de diagnóstico de fallas técnicas.

Ejecutar:  uvicorn app.main:app --reload
Documentación interactiva: http://localhost:8000/docs   |   Demo: http://localhost:8000/
"""
from datetime import datetime, timezone
from typing import Literal

from bson import ObjectId
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app import config, rag
from app.db import get_client, get_db
from app.ingest import construir_chunks
from app.search import (buscar_chunks, buscar_hibrida, buscar_imagenes_por_imagen, buscar_imagenes_por_texto,
                        buscar_texto, registrar_consulta)

app = FastAPI(title="RAG — Diagnóstico inteligente de fallas técnicas", version="1.0",
              description="Bases de Datos No Relacionales — Universidad de Caldas. MongoDB Atlas + FastAPI.")
app.mount("/data/imagenes", StaticFiles(directory=config.ROOT / "data" / "imagenes"), name="imagenes")

Estrategia = Literal["fixed-size", "sentence-aware", "semantic"]
TipoEquipo = Literal["portatil", "pc_escritorio", "impresora", "router", "monitor", "proyector", "general"]


def salida(obj):
    """Convierte ObjectId y fechas a texto para responder JSON."""
    return jsonable_encoder(obj, custom_encoder={ObjectId: str, datetime: lambda d: d.isoformat()})


def usuario_id(codigo: str | None):
    if not codigo:
        return None
    u = get_db().usuarios.find_one({"codigo": codigo}, {"_id": 1})
    if not u:
        raise HTTPException(404, f"Usuario {codigo} no existe")
    return u["_id"]


# ----------------------------------------------------------------------------- modelos
class Filtros(BaseModel):
    tipo_equipo: TipoEquipo | None = None
    marca: str | None = None
    categoria: str | None = None
    tipo_documento: Literal["caso_tecnico", "manual", "ficha_solucion"] | None = None
    fecha_desde: str | None = Field(None, examples=["2025-01-01"])
    fecha_hasta: str | None = Field(None, examples=["2026-12-31"])


class SearchRequest(BaseModel):
    query: str = Field(..., examples=["el portátil se apaga solo y el ventilador suena muy fuerte"])
    modo: Literal["vectorial", "texto", "hibrida"] = "vectorial"
    k: int = Field(5, ge=1, le=20)
    estrategia: Estrategia | None = None
    filtros: Filtros | None = None
    usuario: str | None = Field("USR-01", description="código del usuario para guardar el historial")


class ImageSearchRequest(BaseModel):
    texto: str = Field(..., examples=["pantalla azul con error de memoria"])
    k: int = Field(5, ge=1, le=20)
    filtros: Filtros | None = None
    usuario: str | None = "USR-01"


class RagRequest(BaseModel):
    pregunta: str = Field(..., examples=["La impresora dice que las almohadillas de tinta llegaron al final de su vida útil"])
    k: int = Field(5, ge=1, le=10)
    estrategia: Estrategia | None = None
    filtros: Filtros | None = None
    usuario: str | None = "USR-01"


class NuevoCaso(BaseModel):
    titulo: str = Field(..., min_length=3)
    contenido_texto: str = Field(..., min_length=20)
    tipo_equipo: TipoEquipo
    categoria: str
    marca: str
    modelo: str | None = None
    equipo_codigo: str | None = Field(None, examples=["EQ-001"])
    sintomas: list[str] = []
    codigos_error: list[str] = []
    atributos_tecnicos: dict = Field({}, description="atributos libres según el tipo de equipo")
    pasos_solucion: list[str] = []
    estado: Literal["resuelto", "en_proceso", "abierto"] = "abierto"
    autor: str = "API"


def _filtros(f: Filtros | None) -> dict:
    return f.model_dump(exclude_none=True) if f else {}


# ----------------------------------------------------------------------------- endpoints
@app.get("/", include_in_schema=False)
def demo():
    return FileResponse(config.ROOT / "app" / "static" / "index.html")


@app.get("/health", tags=["sistema"])
def health():
    info = get_client().server_info()
    db = get_db()
    return {"mongodb": info["version"], "base_datos": config.DB_NAME,
            "colecciones": {c: db[c].estimated_document_count() for c in sorted(db.list_collection_names())}}


@app.post("/search", tags=["búsqueda"], summary="RF-01/02/03: búsqueda vectorial, de texto o híbrida con filtros")
def search(req: SearchRequest):
    filtros = _filtros(req.filtros)
    if req.modo == "vectorial":
        resultados = buscar_chunks(req.query, req.k, req.estrategia, filtros)
    elif req.modo == "texto":
        resultados = buscar_texto(req.query, req.k, filtros)
    else:
        resultados = buscar_hibrida(req.query, req.k, req.estrategia, filtros)
    estrategia = (req.estrategia or config.ESTRATEGIA_POR_DEFECTO) if req.modo != "texto" else None
    consulta_id = registrar_consulta(req.query, req.modo, resultados, usuario_id(req.usuario), estrategia, filtros, req.k)
    return salida({"consulta_id": consulta_id, "modo": req.modo, "estrategia_chunking": estrategia, "resultados": resultados})


@app.post("/search/images", tags=["búsqueda"], summary="RF-04: imágenes similares a una descripción (CLIP)")
def search_images(req: ImageSearchRequest):
    filtros = _filtros(req.filtros)
    resultados = buscar_imagenes_por_texto(req.texto, req.k, filtros)
    consulta_id = registrar_consulta(req.texto, "imagen_texto", resultados, usuario_id(req.usuario), None, filtros, req.k)
    return salida({"consulta_id": consulta_id, "resultados": resultados})


@app.post("/search/images/upload", tags=["búsqueda"], summary="RF-04: imágenes similares a una fotografía (CLIP)")
async def search_images_upload(archivo: UploadFile = File(...), k: int = Form(5), tipo_equipo: str | None = Form(None),
                               usuario: str | None = Form("USR-01")):
    contenido = await archivo.read()
    filtros = {"tipo_equipo": tipo_equipo} if tipo_equipo else {}
    resultados = buscar_imagenes_por_imagen(contenido, k, filtros)
    consulta_id = registrar_consulta(f"[imagen] {archivo.filename}", "imagen_imagen", resultados, usuario_id(usuario), None, filtros, k)
    return salida({"consulta_id": consulta_id, "resultados": resultados})


@app.post("/rag", tags=["RAG"], summary="RF-05: diagnóstico sugerido a partir de los casos recuperados")
def rag_endpoint(req: RagRequest):
    return salida(rag.responder(req.pregunta, req.k, req.estrategia, _filtros(req.filtros), usuario_id(req.usuario)))


@app.get("/users/{codigo}/history", tags=["usuarios"], summary="RF-06: últimas 20 consultas del usuario (arreglo embebido)")
def history(codigo: str):
    u = get_db().usuarios.find_one({"codigo": codigo}, {"nombre": 1, "rol": 1, "historial_consultas": 1})
    if not u:
        raise HTTPException(404, "Usuario no encontrado")
    u["historial_consultas"] = list(reversed(u.get("historial_consultas", [])))
    return salida(u)


@app.get("/documents/{codigo}", tags=["documentos"], summary="Patrón 2: caso completo con equipo e imágenes")
def documento(codigo: str):
    pipeline = [
        {"$match": {"codigo": codigo}},
        {"$lookup": {"from": "equipos", "localField": "equipo_id", "foreignField": "_id", "as": "equipo"}},
        {"$unwind": {"path": "$equipo", "preserveNullAndEmptyArrays": True}},
        {"$lookup": {"from": "imagenes", "localField": "_id", "foreignField": "doc_id", "as": "imagenes",
                     "pipeline": [{"$project": {"embedding": 0}}]}},
    ]
    r = list(get_db().documentos.aggregate(pipeline))
    if not r:
        raise HTTPException(404, "Documento no encontrado")
    return salida(r[0])


@app.post("/documents", tags=["documentos"], summary="RF-07: registrar un caso técnico nuevo y vectorizarlo")
def nuevo_documento(caso: NuevoCaso):
    db = get_db()
    ultimo = db.documentos.find_one({"codigo": {"$regex": "^CASO-"}}, {"codigo": 1}, sort=[("codigo", -1)])
    numero = int(ultimo["codigo"].split("-")[1]) + 1 if ultimo else 1
    doc = {
        "codigo": f"CASO-{numero:04d}", "titulo": caso.titulo, "tipo_documento": "caso_tecnico", "idioma": "es",
        "fecha": datetime.now(timezone.utc), "fuente": "Registrado desde la API", "contenido_texto": caso.contenido_texto,
        "metadatos": {"autor": caso.autor, "categoria": caso.categoria, "tipo_equipo": caso.tipo_equipo,
                      "marca": caso.marca, "modelo": caso.modelo or "", "etiquetas": []},
        "sintomas": caso.sintomas, "atributos_tecnicos": caso.atributos_tecnicos, "estado": caso.estado,
    }
    if caso.codigos_error:
        doc["codigos_error"] = caso.codigos_error
    if caso.pasos_solucion:
        doc["pasos_solucion"] = [{"orden": i + 1, "accion": p} for i, p in enumerate(caso.pasos_solucion)]
    if caso.equipo_codigo:
        eq = db.equipos.find_one({"codigo": caso.equipo_codigo}, {"_id": 1})
        if not eq:
            raise HTTPException(404, "Equipo no encontrado")
        doc["equipo_id"] = eq["_id"]
    doc["_id"] = db.documentos.insert_one(doc).inserted_id
    total = 0
    for estrategia in config.ESTRATEGIAS:
        chunks = construir_chunks([doc], estrategia)
        if chunks:
            db.chunks.insert_many(chunks)
            total += len(chunks)
    return salida({"codigo": doc["codigo"], "_id": doc["_id"], "chunks_creados": total})


@app.get("/equipos/{codigo}/incidentes", tags=["equipos"], summary="Patrón 4: historial de incidentes de un equipo")
def incidentes(codigo: str, categoria: str | None = None):
    db = get_db()
    eq = db.equipos.find_one({"codigo": codigo})
    if not eq:
        raise HTTPException(404, "Equipo no encontrado")
    q = {"equipo_id": eq["_id"]}
    if categoria:
        q["metadatos.categoria"] = categoria
    casos = list(db.documentos.find(q, {"codigo": 1, "titulo": 1, "fecha": 1, "estado": 1, "metadatos.categoria": 1,
                                        "codigos_error": 1}).sort("fecha", -1))  # usa idx_equipo_categoria
    return salida({"equipo": eq, "total": len(casos), "incidentes": casos})


@app.get("/experimento", tags=["experimento"], summary="Resultados agregados del experimento de chunking")
def experimento():
    pipeline = [
        {"$group": {"_id": "$estrategia_chunking", "consultas": {"$sum": 1}, "hit_rate": {"$avg": {"$cond": ["$hit", 1, 0]}},
                    "doc_hit_rate": {"$avg": {"$cond": ["$doc_hit", 1, 0]}}, "mrr": {"$avg": "$reciprocal_rank"},
                    "precision": {"$avg": "$precision"}}},
        {"$sort": {"mrr": -1}},
    ]
    resumen = list(get_db().evaluaciones.aggregate(pipeline))
    chunks = list(get_db().chunks.aggregate([
        {"$group": {"_id": {"estrategia": "$estrategia_chunking", "tipo": "$tipo_documento"},
                    "chunks": {"$sum": 1}, "tokens_promedio": {"$avg": "$num_tokens"}}},
        {"$sort": {"_id.estrategia": 1, "_id.tipo": 1}},
    ]))
    return salida({"metricas": resumen, "chunks_por_estrategia": chunks})

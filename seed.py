"""Carga el dataset en MongoDB: equipos, usuarios, documentos, chunks (3 estrategias) e imágenes.

Borra los datos anteriores de cada colección para poder ejecutarse varias veces.
La primera vez descarga los modelos de embeddings (~1,5 GB en total).

Uso:
    python -m scripts.seed
    python -m scripts.seed --estrategias sentence-aware   # solo una estrategia
    python -m scripts.seed --sin-imagenes
    python -m scripts.seed --solo-chunks --estrategias semantic   # rehace solo esos chunks (datos intactos)
    python -m scripts.seed --solo-imagenes                        # rehace solo la colección imagenes
"""
import argparse
import json
import time
from pathlib import Path
from statistics import mean

from app import config
from app.db import get_db
from app.ingest import construir_chunks, parse_fecha

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def cargar(nombre):
    return json.loads((DATA / nombre).read_text(encoding="utf-8"))


def cargar_chunks(db, docs, estrategia):
    t = time.time()
    chunks = construir_chunks(docs, estrategia)
    for i in range(0, len(chunks), 500):
        db.chunks.insert_many(chunks[i:i + 500])
    manuales = [c for c in chunks if c["tipo_documento"] == "manual"]
    print(f"chunks {estrategia:15s}: {len(chunks):4d} total | {len(manuales):3d} de manuales | "
          f"{mean(c['num_tokens'] for c in chunks):.0f} tokens promedio | {time.time() - t:.0f}s")


def cargar_imagenes(db, doc_id):
    from app.embeddings import embed_images
    print("Cargando CLIP para las imágenes...")
    imagenes = [i for i in cargar("imagenes/imagenes.json") if (ROOT / i["ruta_archivo"]).exists()]
    vectores = embed_images([str(ROOT / i["ruta_archivo"]) for i in imagenes])
    for img, v in zip(imagenes, vectores):
        img["doc_id"] = doc_id[img.pop("doc_codigo")]
        img["embedding"] = v
        img["modelo"] = config.CLIP_IMAGE_MODEL
    db.imagenes.insert_many(imagenes)
    print(f"imágenes:   {len(imagenes)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--estrategias", nargs="+", default=config.ESTRATEGIAS, choices=config.ESTRATEGIAS)
    parser.add_argument("--sin-imagenes", action="store_true")
    parser.add_argument("--solo-chunks", action="store_true", help="rehace solo los chunks de las estrategias indicadas")
    parser.add_argument("--solo-imagenes", action="store_true", help="rehace solo la colección imagenes")
    args = parser.parse_args()
    db = get_db()
    t0 = time.time()

    if args.solo_chunks:
        docs = list(db.documentos.find())
        for estrategia in args.estrategias:
            db.chunks.delete_many({"estrategia_chunking": estrategia})
            cargar_chunks(db, docs, estrategia)
        print(f"Chunks regenerados en {time.time() - t0:.0f}s")
        return
    if args.solo_imagenes:
        db.imagenes.delete_many({})
        cargar_imagenes(db, {d["codigo"]: d["_id"] for d in db.documentos.find({}, {"codigo": 1})})
        print(f"Imágenes regeneradas en {time.time() - t0:.0f}s")
        return

    for c in ["chunks", "imagenes", "documentos", "equipos", "usuarios", "consultas", "evaluaciones"]:
        db[c].delete_many({})

    # equipos
    equipos = cargar("equipos.json")
    for e in equipos:
        e["fecha_compra"] = parse_fecha(e["fecha_compra"])
    db.equipos.insert_many(equipos)
    equipo_id = {e["codigo"]: e["_id"] for e in equipos}
    print(f"equipos:    {len(equipos)}")

    # usuarios
    usuarios = cargar("usuarios.json")
    for u in usuarios:
        u["historial_consultas"] = []
    db.usuarios.insert_many(usuarios)
    print(f"usuarios:   {len(usuarios)}")

    # documentos
    docs = cargar("documentos.json")
    for d in docs:
        d["fecha"] = parse_fecha(d["fecha"])
        codigo_eq = d.pop("equipo_codigo", None)
        if codigo_eq:
            d["equipo_id"] = equipo_id[codigo_eq]
    db.documentos.insert_many(docs)
    doc_id = {d["codigo"]: d["_id"] for d in docs}
    print(f"documentos: {len(docs)}")

    # chunks por estrategia
    print("Cargando el modelo de embeddings de texto (la primera vez se descarga)...")
    for estrategia in args.estrategias:
        cargar_chunks(db, docs, estrategia)

    if not args.sin_imagenes:
        cargar_imagenes(db, doc_id)

    print(f"Carga completa en {time.time() - t0:.0f}s. Siguiente paso: python -m scripts.check_connection")


if __name__ == "__main__":
    main()

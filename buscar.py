"""Búsquedas desde la terminal, mostrando el pipeline que se envía a MongoDB.

Ejemplos:
    python -m scripts.buscar "el portátil se apaga y el ventilador suena fuerte"
    python -m scripts.buscar "almohadillas de tinta" --tipo impresora --k 3 --ver-pipeline
    python -m scripts.buscar "pantallazo azul" --estrategia semantic --doc manual
    python -m scripts.buscar "MEMORY_MANAGEMENT" --modo texto
    python -m scripts.buscar "pantallazo azul memoria" --modo hibrida
    python -m scripts.buscar "router con luz roja" --modo imagen
    python -m scripts.buscar "no enciende" --marca Lenovo --desde 2026-01-01
"""
import argparse
import json

from app import config
from app import search
from app.search import filtro_documentos, pipeline_chunks


def main():
    p = argparse.ArgumentParser(description="Búsquedas en el RAG desde la terminal")
    p.add_argument("consulta")
    p.add_argument("--modo", choices=["vectorial", "texto", "hibrida", "imagen"], default="vectorial")
    p.add_argument("--k", type=int, default=5)
    p.add_argument("--estrategia", choices=config.ESTRATEGIAS, default=config.ESTRATEGIA_POR_DEFECTO)
    p.add_argument("--tipo", help="tipo_equipo: portatil, pc_escritorio, impresora, router, monitor, proyector")
    p.add_argument("--marca")
    p.add_argument("--categoria")
    p.add_argument("--doc", help="tipo_documento: caso_tecnico, manual, ficha_solucion")
    p.add_argument("--desde", help="fecha mínima AAAA-MM-DD")
    p.add_argument("--hasta", help="fecha máxima AAAA-MM-DD")
    p.add_argument("--ver-pipeline", action="store_true", help="imprime el pipeline enviado a MongoDB")
    a = p.parse_args()

    filtros = {k: v for k, v in {"tipo_equipo": a.tipo, "marca": a.marca, "categoria": a.categoria,
                                 "tipo_documento": a.doc, "fecha_desde": a.desde, "fecha_hasta": a.hasta}.items() if v}

    if a.ver_pipeline:
        if a.modo in ("vectorial", "hibrida"):
            pipe = pipeline_chunks([0.0] * 3, a.k, a.estrategia, filtros)
            pipe[0]["$vectorSearch"]["queryVector"] = "[... 384 números calculados con multilingual-e5-small ...]"
            print("Pipeline de $vectorSearch sobre 'chunks':")
            print(json.dumps(pipe, indent=2, ensure_ascii=False, default=str))
        if a.modo in ("texto", "hibrida"):
            print("Filtro de find() sobre 'documentos':")
            print(json.dumps({"$text": {"$search": a.consulta, "$language": "spanish"}, **filtro_documentos(filtros)},
                             indent=2, ensure_ascii=False, default=str))
        print()

    if a.modo == "vectorial":
        res = search.buscar_chunks(a.consulta, a.k, a.estrategia, filtros)
    elif a.modo == "texto":
        res = search.buscar_texto(a.consulta, a.k, filtros)
    elif a.modo == "hibrida":
        res = search.buscar_hibrida(a.consulta, a.k, a.estrategia, filtros)
    else:
        res = search.buscar_imagenes_por_texto(a.consulta, a.k, filtros)

    print(f"{len(res)} resultados · modo {a.modo}" + (f" · estrategia {a.estrategia}" if a.modo in ("vectorial", "hibrida") else "")
          + (f" · filtros {filtros}" if filtros else ""))
    print("-" * 100)
    for i, r in enumerate(res, start=1):
        d = r["documento"]
        print(f"{i}. score {r['score']:.4f} | {d['codigo']} | {d['tipo_documento']} | {d['metadatos']['tipo_equipo']} | {d['metadatos']['marca']}")
        print(f"   {d['titulo']}")
        texto = r.get("descripcion") or r.get("chunk_texto", "")
        print(f"   {texto[:220].replace(chr(10), ' ')}...")
        if r.get("ruta_archivo"):
            print(f"   imagen: {r['ruta_archivo']}")
        print()


if __name__ == "__main__":
    main()

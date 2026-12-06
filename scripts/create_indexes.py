"""Crea los índices de Atlas Vector Search de chunks e imágenes.

En algunos clústeres gratuitos (M0) el driver no puede crear índices de búsqueda. Si falla,
el script guarda las definiciones en la carpeta indexes/ para pegarlas en la interfaz web:
Atlas → Cluster → Atlas Search → Create Search Index → Vector Search → JSON Editor.

Uso:
    python -m scripts.create_indexes          # crea los índices
    python -m scripts.create_indexes --estado # solo muestra el estado
"""
import argparse
import json
import time
from pathlib import Path

from pymongo.operations import SearchIndexModel

from app import config
from app.db import get_db
from app.schema import VECTOR_INDEX_CHUNKS, VECTOR_INDEX_IMAGENES

INDICES = [
    ("chunks", config.VECTOR_INDEX_CHUNKS, VECTOR_INDEX_CHUNKS),
    ("imagenes", config.VECTOR_INDEX_IMAGENES, VECTOR_INDEX_IMAGENES),
]
CARPETA = Path(__file__).resolve().parent.parent / "indexes"


def estado(db):
    for coleccion, nombre, _ in INDICES:
        try:
            info = [i for i in db[coleccion].list_search_indexes() if i["name"] == nombre]
            print(f"  {coleccion}.{nombre}: {info[0].get('status', '?') if info else 'NO EXISTE'}")
        except Exception as e:  # noqa: BLE001
            print(f"  {coleccion}.{nombre}: no se pudo consultar desde el driver ({str(e)[:90]})")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--estado", action="store_true")
    args = parser.parse_args()
    db = get_db()
    if args.estado:
        estado(db)
        return

    CARPETA.mkdir(exist_ok=True)
    manuales = []
    for coleccion, nombre, definicion in INDICES:
        ruta = CARPETA / f"{coleccion}_{nombre}.json"
        ruta.write_text(json.dumps(definicion, indent=2), encoding="utf-8")
        try:
            existentes = [i["name"] for i in db[coleccion].list_search_indexes()]
            if nombre in existentes:
                db[coleccion].update_search_index(nombre, definicion)
                print(f"  actualizado {coleccion}.{nombre}")
            else:
                db[coleccion].create_search_index(SearchIndexModel(definition=definicion, name=nombre, type="vectorSearch"))
                print(f"  creado {coleccion}.{nombre}")
        except Exception as e:  # noqa: BLE001
            manuales.append((coleccion, nombre, ruta))
            print(f"  No se pudo crear {coleccion}.{nombre} desde el driver: {str(e)[:120]}")

    if manuales:
        print("\nCréenlos a mano en Atlas → Atlas Search → Create Search Index → 'Vector Search' → JSON Editor:")
        for coleccion, nombre, ruta in manuales:
            print(f"  - Base: {config.DB_NAME} | Colección: {coleccion} | Nombre: {nombre} | Definición: {ruta}")
        return

    print("Esperando a que los índices queden READY (puede tardar 1-2 minutos)...")
    for _ in range(40):
        listos = True
        for coleccion, nombre, _ in INDICES:
            info = [i for i in db[coleccion].list_search_indexes() if i["name"] == nombre]
            if not info or not info[0].get("queryable"):
                listos = False
        if listos:
            break
        time.sleep(5)
    estado(db)


if __name__ == "__main__":
    main()

"""Crea las colecciones con su validador $jsonSchema y los índices normales (B-tree y texto).

Uso:
    python -m scripts.init            # crea o actualiza
    python -m scripts.init --reset    # borra la base de datos y la crea de nuevo
"""
import argparse

from pymongo.errors import CollectionInvalid, OperationFailure

from app import config
from app.db import get_db
from app.schema import INDICES, VALIDADORES


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--reset", action="store_true", help="borra todas las colecciones antes de crearlas")
    args = parser.parse_args()
    db = get_db()

    if args.reset:
        for nombre in VALIDADORES:
            db.drop_collection(nombre)
        print(f"Base de datos '{config.DB_NAME}' reiniciada.")

    existentes = set(db.list_collection_names())
    for nombre, esquema in VALIDADORES.items():
        opciones = {"validator": {"$jsonSchema": esquema}, "validationLevel": "strict", "validationAction": "error"}
        if nombre in existentes:
            try:
                db.command({"collMod": nombre, **opciones})
                print(f"  validador actualizado: {nombre}")
            except OperationFailure as e:
                print(f"  No se pudo actualizar {nombre} ({e.code}). Ejecuten con --reset o den rol 'Atlas admin' al usuario.")
        else:
            try:
                db.create_collection(nombre, **opciones)
                print(f"  colección creada:      {nombre}")
            except CollectionInvalid:
                db.command({"collMod": nombre, **opciones})

    for coleccion, campos, opciones in INDICES:
        db[coleccion].create_index(campos, **opciones)
        print(f"  índice {coleccion}.{opciones['name']}")
    print("Listo. Siguiente paso: python -m scripts.create_indexes")


if __name__ == "__main__":
    main()

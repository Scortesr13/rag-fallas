"""Verifica la conexión y deja evidencia en resultados/evidencia_conexion.txt:
versión del servidor, colecciones con su número de documentos, índices y una búsqueda vectorial de prueba.

Uso: python -m scripts.check_connection
"""
from datetime import datetime
from pathlib import Path

from app import config
from app.db import get_client, get_db

SALIDA = Path(__file__).resolve().parent.parent / "resultados" / "evidencia_conexion.txt"


def main():
    lineas = []
    log = lambda s="": (print(s), lineas.append(s))  # noqa: E731
    cliente = get_client()
    db = get_db()
    log(f"Fecha de verificación: {datetime.now():%Y-%m-%d %H:%M:%S}")
    log(f"ping: {cliente.admin.command('ping')}")
    info = cliente.server_info()
    log(f"Versión de MongoDB: {info['version']}")
    hosts = cliente.topology_description.server_descriptions().keys()
    log(f"Hosts del clúster: {', '.join(f'{h}:{p}' for h, p in hosts)}")
    log(f"Base de datos: {config.DB_NAME}")
    log()
    log("Colecciones (documentos | índices):")
    for nombre in sorted(db.list_collection_names()):
        indices = [i["name"] for i in db[nombre].list_indexes()]
        log(f"  {nombre:13s} {db[nombre].count_documents({}):5d} | {', '.join(indices)}")
    log()
    log("Índices de búsqueda vectorial:")
    for coleccion in ["chunks", "imagenes"]:
        try:
            for i in db[coleccion].list_search_indexes():
                log(f"  {coleccion}.{i['name']}: {i.get('status')} (queryable={i.get('queryable')})")
        except Exception as e:  # noqa: BLE001
            log(f"  {coleccion}: no se puede listar desde el driver en este tier ({str(e)[:80]}). Revísenlo en la interfaz de Atlas.")
    log()
    log("Prueba de $vectorSearch:")
    try:
        from app.search import buscar_chunks
        resultados = buscar_chunks("el portátil se apaga y el ventilador suena fuerte", k=3)
        for r in resultados:
            log(f"  {r['score']:.3f} | {r['estrategia_chunking']} | {r['documento']['codigo']} | {r['chunk_texto'][:70]}...")
        if not resultados:
            log("  Sin resultados: ¿el índice vectorial ya está READY y se ejecutó scripts.seed?")
    except Exception as e:  # noqa: BLE001
        log(f"  Error: {e}")
    SALIDA.parent.mkdir(exist_ok=True)
    SALIDA.write_text("\n".join(lineas), encoding="utf-8")
    print(f"\nEvidencia guardada en {SALIDA}")


if __name__ == "__main__":
    main()

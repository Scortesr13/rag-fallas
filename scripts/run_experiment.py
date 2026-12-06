"""Experimento de chunking: 10 consultas de prueba × 3 estrategias, k = 5.

Para cada consulta se buscan chunks solo en manuales (los casos cortos producen un único chunk
con cualquier estrategia, así que la comparación solo es informativa sobre documentos largos).

Un chunk es RELEVANTE si pertenece al manual esperado y contiene todos los términos de relevancia
definidos para la consulta (data/consultas_prueba.json).

Métricas por consulta y estrategia:
  - Hit@5        1 si al menos un chunk relevante aparece en el top 5
  - MRR@5        1 / posición del primer chunk relevante (0 si no hay)
  - Precision@5  chunks relevantes / 5
  - DocHit@5     1 si algún chunk del manual esperado aparece (sin exigir los términos)

Guarda cada búsqueda en `consultas` (con chunk_id y estrategia) y cada medición en `evaluaciones`.
Uso:
    python -m scripts.run_experiment
    python -m scripts.run_experiment --con-rag    # además genera la respuesta RAG de cada consulta
"""
import argparse
import csv
import json
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

from app import config
from app.db import get_db
from app.search import buscar_chunks, registrar_consulta

ROOT = Path(__file__).resolve().parent.parent
K = 5


def normalizar(texto: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if unicodedata.category(c) != "Mn")


def es_relevante(resultado: dict, prueba: dict) -> bool:
    if resultado["documento"]["codigo"] != prueba["doc_esperado"]:
        return False
    texto = normalizar(resultado["chunk_texto"])
    return all(normalizar(t) in texto for t in prueba["terminos_relevancia"])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--con-rag", action="store_true")
    args = parser.parse_args()
    db = get_db()
    pruebas = json.loads((ROOT / "data" / "consultas_prueba.json").read_text(encoding="utf-8"))
    db.evaluaciones.delete_many({})
    db.consultas.delete_many({"tipo_busqueda": "experimento"})

    filas = []
    for estrategia in config.ESTRATEGIAS:
        for p in pruebas:
            filtros = {**p["filtros"], "tipo_documento": "manual"}
            resultados = buscar_chunks(p["pregunta"], K, estrategia, filtros)
            marcas = [es_relevante(r, p) for r in resultados]
            primero = next((i for i, m in enumerate(marcas) if m), None)
            fila = {
                "consulta": p["id"], "estrategia": estrategia,
                "hit": primero is not None,
                "rr": round(1 / (primero + 1), 3) if primero is not None else 0.0,
                "precision": round(sum(marcas) / K, 3),
                "doc_hit": any(r["documento"]["codigo"] == p["doc_esperado"] for r in resultados),
                "score_top1": round(resultados[0]["score"], 4) if resultados else 0.0,
                "top1": resultados[0]["chunk_texto"][:160].replace("\n", " ") if resultados else "",
            }
            consulta_id = registrar_consulta(p["pregunta"], "experimento", resultados, None, estrategia, filtros, K)
            db.evaluaciones.insert_one({
                "consulta_id": consulta_id, "consulta_prueba": p["id"], "estrategia_chunking": estrategia, "k": K,
                "hit": fila["hit"], "doc_hit": fila["doc_hit"], "reciprocal_rank": float(fila["rr"]),
                "precision": float(fila["precision"]), "fecha": datetime.now(timezone.utc),
            })
            filas.append(fila)
            print(f"{estrategia:15s} {p['id']}  hit={int(fila['hit'])} rr={fila['rr']:.2f} p@5={fila['precision']:.2f}")

    # resumen por estrategia
    resumen = []
    for estrategia in config.ESTRATEGIAS:
        fs = [f for f in filas if f["estrategia"] == estrategia]
        n = len(fs)
        stats = list(db.chunks.aggregate([
            {"$match": {"estrategia_chunking": estrategia, "tipo_documento": "manual"}},
            {"$group": {"_id": None, "n": {"$sum": 1}, "tokens": {"$avg": "$num_tokens"}}}]))
        resumen.append({
            "estrategia": estrategia,
            "hit@5": round(sum(f["hit"] for f in fs) / n, 2),
            "mrr@5": round(sum(f["rr"] for f in fs) / n, 3),
            "precision@5": round(sum(f["precision"] for f in fs) / n, 3),
            "dochit@5": round(sum(f["doc_hit"] for f in fs) / n, 2),
            "chunks_manuales": stats[0]["n"] if stats else 0,
            "tokens_promedio": round(stats[0]["tokens"]) if stats else 0,
        })

    salida = ROOT / "resultados"
    salida.mkdir(exist_ok=True)
    with open(salida / "experimento_detalle.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()))
        w.writeheader()
        w.writerows(filas)

    md = ["# Resultados del experimento de chunking", "",
          f"Fecha: {datetime.now():%Y-%m-%d %H:%M} · k = {K} · modelo: {config.TEXT_MODEL} · búsqueda solo en manuales", "",
          "| Estrategia | Hit@5 | MRR@5 | Precision@5 | DocHit@5 | Chunks (manuales) | Tokens promedio |",
          "|---|---|---|---|---|---|---|"]
    for r in sorted(resumen, key=lambda x: -x["mrr@5"]):
        md.append(f"| {r['estrategia']} | {r['hit@5']} | {r['mrr@5']} | {r['precision@5']} | {r['dochit@5']} | {r['chunks_manuales']} | {r['tokens_promedio']} |")
    md += ["", "## Detalle por consulta", "", "| Consulta | Estrategia | Hit | RR | P@5 | Top-1 (inicio del fragmento) |", "|---|---|---|---|---|---|"]
    for f in sorted(filas, key=lambda x: (x["consulta"], x["estrategia"])):
        md.append(f"| {f['consulta']} | {f['estrategia']} | {int(f['hit'])} | {f['rr']} | {f['precision']} | {f['top1'][:90].replace('|', '/')}… |")

    if args.con_rag:
        from app.rag import responder
        mejor = max(resumen, key=lambda x: x["mrr@5"])["estrategia"]
        md += ["", f"## Respuestas RAG (estrategia {mejor}) frente a la respuesta esperada", ""]
        for p in pruebas:
            r = responder(p["pregunta"], 5, mejor, p["filtros"])
            md += [f"### {p['id']}. {p['pregunta']}", "", f"**Esperada:** {p['respuesta_esperada']}", "",
                   f"**Generada ({r['modelo_llm']}):**", "", r["respuesta"], ""]
            print(f"RAG {p['id']} listo")

    (salida / "experimento_chunking.md").write_text("\n".join(md), encoding="utf-8")
    print("\nResumen:")
    for r in resumen:
        print(r)
    print(f"\nResultados en {salida / 'experimento_chunking.md'}")


if __name__ == "__main__":
    main()

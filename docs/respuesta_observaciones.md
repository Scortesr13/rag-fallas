# Respuesta a las observaciones de la primera entrega

| Observación del profesor | Qué se cambió | Dónde verlo |
|---|---|---|
| No hay repositorio, clúster ni scripts; la versión es "8.x" y la región está por confirmar | Scripts `init.py`, `create_indexes.py`, `seed.py` y `check_connection.py`. Este último imprime la versión exacta, los hosts del clúster, las colecciones y una búsqueda vectorial de prueba | `scripts/`, `resultados/evidencia_conexion.txt` |
| Faltan las diez consultas de prueba, las métricas, el valor de k y la respuesta esperada | 10 consultas con filtro, documento esperado, términos de relevancia y respuesta esperada. k = 5; métricas Hit@5, MRR@5, Precision@5 y DocHit@5 | `data/consultas_prueba.json`, `scripts/run_experiment.py`, `resultados/experimento_chunking.md` |
| Los casos cortos producen un solo fragmento: la comparación solo informa sobre manuales | 7 manuales largos (~1.500 palabras cada uno). El experimento filtra `tipo_documento = manual` | `scripts/generate_dataset.py` |
| `$vectorSearch` solo prefiltra por campos de la colección indexada | Cada chunk copia `tipo_equipo`, `marca`, `categoria`, `fecha`, `idioma` y `tipo_documento`, y todos están declarados como `filter` en `vector_index` | `app/ingest.py` (`campos_filtro`), `app/schema.py` (`VECTOR_INDEX_CHUNKS`) |
| `consultas` no guarda el chunk recuperado ni la estrategia | Cada resultado guarda `posicion`, `score`, `chunk_id`, `doc_id` (o `imagen_id`), y la consulta guarda `estrategia_chunking`, `filtros` y `k` | `app/search.py` (`registrar_consulta`) |
| Solo tres patrones de acceso; faltan el historial, la búsqueda por imagen y los incidentes de un equipo | Siete patrones de acceso (ver abajo), cada uno con su endpoint | `app/main.py` |
| La variabilidad del modelo documental no se concreta | `atributos_tecnicos` cambia según el equipo: `temperatura_cpu_c` en un portátil, `contador_paginas` y `tecnologia` en una impresora, `firmware`, `bandas_activas` e `isp` en un router, `horas_lampara` en un proyector. `codigos_error` y `pasos_solucion` (con `orden` y `accion`) solo existen cuando aplican. Los casos abiertos no tienen `pasos_solucion`. Los manuales tienen `secciones` y `version` | `data/documentos.json` |
| La búsqueda vectorial también existe en PostgreSQL con pgvector | El argumento no es "tener vectores". Un caso se lee completo (síntomas, códigos, atributos variables, diagnóstico y pasos) con una sola lectura y sin uniones. Con pgvector se necesitarían tablas de pasos, códigos y atributos por tipo de equipo (o columnas JSONB, que es adoptar el modelo documental dentro de SQL). Además, los vectores, los filtros y los metadatos viven en la misma base y se consultan en un pipeline | sección de justificación |
| Justificaciones incorrectas para imágenes ("archivos grandes") y chunks ("muchos fragmentos") | Razón corregida: `$vectorSearch` devuelve cada chunk o imagen como un resultado independiente con su propio vector, así que deben ser documentos propios en su colección | sección de modelado |
| Referencia en ambos sentidos entre caso e imagen | Se eliminó `documentos.imagenes[]`. Solo queda `imagenes.doc_id` (el hijo referencia al padre), con el índice `idx_doc`. El detalle del caso trae las imágenes con `$lookup` | `app/schema.py`, `GET /documents/{codigo}` |
| El índice de texto usa inglés por defecto | `idx_texto` usa `default_language: "spanish"` y pesos (título ×3) | `app/schema.py` |
| Validación: falta el tipo de los elementos del vector, un conjunto cerrado de idiomas y los validadores de las demás colecciones | `embedding.items.bsonType = "double"`, `idioma` con `enum ["es", "en"]` y `$jsonSchema` completo en las 7 colecciones (historial con `maxItems: 20`, rangos en métricas, patrones en códigos y correos) | `app/schema.py` (`VALIDADORES`) |

## Patrones de acceso

| # | Patrón | Frecuencia | L/E | Colecciones | Endpoint |
|---|---|---|---|---|---|
| 1 | Top-k fragmentos similares a los síntomas, filtrando por tipo de equipo, marca, categoría o fecha | Alta | L | chunks (+ documentos por `$lookup`) | `POST /search`, `POST /rag` |
| 2 | Consultar un caso completo con su equipo e imágenes | Alta | L | documentos, equipos, imagenes | `GET /documents/{codigo}` |
| 3 | Registrar un incidente nuevo y vectorizarlo | Media | E | documentos, chunks | `POST /documents` |
| 4 | Historial de incidentes de un equipo por categoría | Media | L | documentos (`idx_equipo_categoria`) | `GET /equipos/{codigo}/incidentes` |
| 5 | Buscar imágenes similares a una foto o a una descripción | Media | L | imagenes | `POST /search/images`, `POST /search/images/upload` |
| 6 | Guardar la consulta y actualizar el historial acotado del usuario | Alta (en cada búsqueda) | E | consultas, usuarios | todos los de búsqueda |
| 7 | Ver las últimas consultas de un usuario | Baja | L | usuarios | `GET /users/{codigo}/history` |

## Modelos

- Texto: `intfloat/multilingual-e5-small`. Es multilingüe (el corpus está en español), genera 384 dimensiones y acepta hasta 512 tokens. Reemplaza a `all-MiniLM-L6-v2`, que está entrenado principalmente en inglés.
- Imágenes: `clip-ViT-B-32` (512 dimensiones). Las consultas de texto para imágenes usan `clip-ViT-B-32-multilingual-v1`, alineado con el mismo espacio vectorial.
- Driver: PyMongo 4.x. Motor está deprecado en favor de la API asíncrona de PyMongo; aquí se usa PyMongo síncrono, y FastAPI ejecuta los endpoints en un pool de hilos.

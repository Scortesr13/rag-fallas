# RAG — Diagnóstico inteligente de fallas técnicas

Proyecto de Bases de Datos No Relacionales (Universidad de Caldas).
Santiago Cortés Ramírez · Jhonatan Felipe Ocampo

Sistema RAG que, a partir de los síntomas de un equipo (portátil, PC, impresora, router, monitor o proyector),
recupera casos técnicos similares, fichas de solución, secciones de manuales y fotografías, y genera un
diagnóstico sugerido con un LLM. Usa **MongoDB Atlas (M0) + Atlas Vector Search + Python/FastAPI**.

## Arquitectura

```
                    ┌──────────────── MongoDB Atlas (M0) ────────────────┐
 Usuario ─► FastAPI │ documentos ◄─ chunks (vector_index, 384 dim)       │
   │         │      │     ▲   └─── imagenes (vector_index_img, 512 dim)  │
   │         │      │ equipos    usuarios (historial ≤ 20)               │
   │         │      │ consultas ─► evaluaciones                          │
   │         │      └────────────────────────────────────────────────────┘
   │   embeddings: multilingual-e5-small (texto) · CLIP ViT-B/32 (imágenes)
   └─► LLM (Gemini / OpenAI / Ollama, o modo extractivo sin LLM)
```

| Colección | Contenido | Volumen |
|---|---|---|
| `documentos` | 90 casos técnicos, 30 fichas de solución y 7 manuales largos | 127 |
| `chunks` | fragmentos con embedding, uno por estrategia de chunking, con los filtros copiados | ~1.200 |
| `imagenes` | ruta, descripción y embedding CLIP de 50 imágenes | 50 |
| `equipos` | inventario con características distintas por tipo | 51 |
| `usuarios` | técnicos con su historial embebido (últimas 20 consultas) | 3 |
| `consultas` | cada búsqueda con los chunks/imágenes recuperados, su puntaje y la estrategia | variable |
| `evaluaciones` | métricas del experimento de chunking por consulta y estrategia | 30 |

## Estructura

```
app/            API y lógica (config, db, schema, chunking, embeddings, ingest, search, rag, llm, main)
app/static/     página de demostración
scripts/        generate_dataset, generate_images, init, create_indexes, seed, check_connection, run_experiment
data/           dataset generado (JSON) e imágenes
indexes/        definiciones JSON de los índices vectoriales (para crearlos a mano si hace falta)
resultados/     evidencia de conexión y resultados del experimento (se generan al ejecutar)
```

## Puesta en marcha

### 0. Requisitos
- Python 3.10, 3.11 o 3.12
- Un clúster **M0** en MongoDB Atlas, un usuario de base de datos con rol **Atlas admin** y la IP permitida en *Network Access*
- (Opcional) API key gratuita de Gemini en https://aistudio.google.com

### 1. Entorno e instalación

Windows (PowerShell):
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Linux / macOS:
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Abran `.env` y pongan su `MONGODB_URI` y, si la tienen, la `GEMINI_API_KEY`.

### 2. Crear la base de datos

```bash
python -m scripts.init --reset        # colecciones con $jsonSchema + índices normales
python -m scripts.create_indexes      # índices de Atlas Vector Search
```

Si `create_indexes` dice que no puede crearlos desde el driver (pasa en algunos M0), créenlos en la web:
Atlas → su clúster → **Atlas Search** → **Create Search Index** → **Atlas Vector Search – JSON Editor**:

| Base de datos | Colección | Nombre del índice | Definición |
|---|---|---|---|
| `rag_fallas` | `chunks` | `vector_index` | `indexes/chunks_vector_index.json` |
| `rag_fallas` | `imagenes` | `vector_index_img` | `indexes/imagenes_vector_index_img.json` |

### 3. Cargar los datos

```bash
python -m scripts.seed
```
La primera vez descarga los modelos (~1,5 GB) y calcula los embeddings: tarda entre 5 y 15 minutos.

### 4. Verificar y medir

```bash
python -m scripts.check_connection          # evidencia en resultados/evidencia_conexion.txt
python -m scripts.run_experiment --con-rag  # resultados/experimento_chunking.md
```

### 5. Levantar la API

```bash
uvicorn app.main:app --reload
```
- Demo: http://localhost:8000
- Swagger: http://localhost:8000/docs

## Endpoints

| Método y ruta | Requerimiento | Operación MongoDB |
|---|---|---|
| `POST /search` (`modo: vectorial`) | RF-01, RF-02 | `$vectorSearch` con `filter` (estrategia, tipo de equipo, marca, categoría, tipo de documento, fecha) + `$lookup` |
| `POST /search` (`modo: texto`) | RF-03 | `$text` sobre `idx_texto` (español) |
| `POST /search` (`modo: hibrida`) | RF-01 + RF-03 | ambas búsquedas combinadas con Reciprocal Rank Fusion |
| `POST /search/images` | RF-04 | `$vectorSearch` sobre `imagenes` con el codificador de texto multilingüe de CLIP |
| `POST /search/images/upload` | RF-04 | `$vectorSearch` con el embedding CLIP de la foto subida |
| `POST /rag` | RF-05 | recuperación + LLM; guarda la consulta y actualiza el historial |
| `GET /users/{codigo}/history` | RF-06 | lectura del arreglo embebido (`$push` + `$slice: -20` al escribir) |
| `POST /documents` | RF-07 | `insertOne` del caso + `insertMany` de sus chunks en las 3 estrategias |
| `GET /documents/{codigo}` | Patrón 2 | `$lookup` a `equipos` e `imagenes` |
| `GET /equipos/{codigo}/incidentes` | Patrón 4 | `find` + `sort` usando `idx_equipo_categoria` |
| `GET /experimento` | Experimento | `$group` sobre `evaluaciones` y `chunks` |
| `GET /health` | Entorno | `buildInfo` + conteo de colecciones |

## Consultas para la demostración

- RAG: «La impresora Epson dice que las almohadillas de tinta llegaron al final de su vida útil»
- RAG con filtro `tipo_equipo = router`: «Los equipos reciben una dirección 169.254 y no tienen red»
- Búsqueda de texto: `MEMORY_MANAGEMENT` (palabra exacta) y luego la misma idea en modo vectorial: «el PC se reinicia con pantalla azul por la memoria»
- Imágenes por descripción: «router con la luz de internet en rojo»
- Imágenes por foto: subir cualquier archivo de `data/imagenes/`
- Filtros: búsqueda vectorial con `marca = Lenovo` y `fecha_desde = 2026-01-01`

## Problemas comunes

| Síntoma | Solución |
|---|---|
| `ServerSelectionTimeoutError` | Agregar su IP (o 0.0.0.0/0) en Atlas → Network Access |
| `not authorized` al crear colecciones | Dar al usuario el rol *Atlas admin* en Database Access |
| `/search` devuelve lista vacía | El índice vectorial no existe, se llama distinto o aún no está READY: revisen Atlas Search |
| `SSL: CERTIFICATE_VERIFY_FAILED` | `pip install --upgrade certifi` |
| La respuesta RAG dice «LLM no disponible» | Revisar `GEMINI_API_KEY`; si el modelo no existe, cambiar `GEMINI_MODEL` en `.env` (por ejemplo `gemini-2.5-flash`) o usar `LLM_PROVIDER=ninguno` |

## Datos

Los casos, fichas y manuales son **sintéticos**, creados para el proyecto a partir de una base de conocimiento de
30 fallas (`scripts/kb_fallas.py`); las 50 imágenes también son sintéticas (`scripts/generate_images.py`). Para agregar
fotografías reales: copiar el archivo a `data/imagenes/`, añadir su entrada en `data/imagenes/imagenes.json`
(`origen: "fotografia"`) y volver a ejecutar `python -m scripts.seed`.

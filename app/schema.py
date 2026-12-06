"""Validadores $jsonSchema e índices de las siete colecciones."""
from pymongo import ASCENDING, DESCENDING, TEXT

TIPOS_EQUIPO = ["portatil", "pc_escritorio", "impresora", "router", "monitor", "proyector", "general"]
IDIOMAS = ["es", "en"]
ESTRATEGIAS = ["fixed-size", "sentence-aware", "semantic"]
NUM = ["int", "long", "double"]


def _vector(dim):
    return {"bsonType": "array", "minItems": dim, "maxItems": dim, "items": {"bsonType": "double"}}


VALIDADORES = {
    "equipos": {
        "bsonType": "object",
        "required": ["codigo", "tipo", "marca", "modelo"],
        "properties": {
            "codigo": {"bsonType": "string", "pattern": "^EQ-[0-9]{3}$"},
            "tipo": {"enum": TIPOS_EQUIPO[:-1]},
            "marca": {"bsonType": "string", "minLength": 1},
            "modelo": {"bsonType": "string", "minLength": 1},
            "serial": {"bsonType": "string"},
            "fecha_compra": {"bsonType": "date"},
            # las características cambian según el tipo de equipo (por eso es un objeto libre)
            "caracteristicas": {"bsonType": "object"},
        },
    },
    "documentos": {
        "bsonType": "object",
        "required": ["codigo", "titulo", "tipo_documento", "idioma", "fecha", "contenido_texto", "metadatos"],
        "properties": {
            "codigo": {"bsonType": "string"},
            "titulo": {"bsonType": "string", "minLength": 3},
            "tipo_documento": {"enum": ["caso_tecnico", "manual", "ficha_solucion"]},
            "idioma": {"enum": IDIOMAS},
            "fecha": {"bsonType": "date"},
            "contenido_texto": {"bsonType": "string", "minLength": 20},
            "metadatos": {
                "bsonType": "object",
                "required": ["tipo_equipo", "categoria", "marca"],
                "properties": {
                    "tipo_equipo": {"enum": TIPOS_EQUIPO},
                    "categoria": {"bsonType": "string"},
                    "marca": {"bsonType": "string"},
                    "etiquetas": {"bsonType": "array", "items": {"bsonType": "string"}},
                },
            },
            "equipo_id": {"bsonType": "objectId"},
            "sintomas": {"bsonType": "array", "items": {"bsonType": "string"}},
            "codigos_error": {"bsonType": "array", "items": {"bsonType": "string"}},
            "atributos_tecnicos": {"bsonType": "object"},
            "diagnostico": {"bsonType": "object"},
            "pasos_solucion": {
                "bsonType": "array",
                "items": {"bsonType": "object", "required": ["orden", "accion"],
                          "properties": {"orden": {"bsonType": "int", "minimum": 1}, "accion": {"bsonType": "string"}}},
            },
            "estado": {"enum": ["resuelto", "en_proceso", "abierto", "vigente"]},
            "tiempo_resolucion_min": {"bsonType": NUM, "minimum": 0},
        },
    },
    "chunks": {
        "bsonType": "object",
        "required": ["doc_id", "chunk_index", "estrategia_chunking", "chunk_texto", "embedding", "modelo",
                     "idioma", "tipo_documento", "tipo_equipo", "categoria", "marca", "fecha"],
        "properties": {
            "doc_id": {"bsonType": "objectId"},
            "chunk_index": {"bsonType": "int", "minimum": 0},
            "estrategia_chunking": {"enum": ESTRATEGIAS},
            "chunk_texto": {"bsonType": "string", "minLength": 1},
            "num_tokens": {"bsonType": "int"},
            "embedding": _vector(384),
            "modelo": {"bsonType": "string"},
            "idioma": {"enum": IDIOMAS},
            "tipo_documento": {"enum": ["caso_tecnico", "manual", "ficha_solucion"]},
            "tipo_equipo": {"enum": TIPOS_EQUIPO},
            "categoria": {"bsonType": "string"},
            "marca": {"bsonType": "string"},
            "fecha": {"bsonType": "date"},
        },
    },
    "imagenes": {
        "bsonType": "object",
        "required": ["codigo", "doc_id", "ruta_archivo", "descripcion", "embedding", "modelo", "tipo_equipo", "categoria"],
        "properties": {
            "codigo": {"bsonType": "string"},
            "doc_id": {"bsonType": "objectId"},
            "ruta_archivo": {"bsonType": "string", "pattern": "\\.(png|jpg|jpeg|webp)$"},
            "descripcion": {"bsonType": "string", "minLength": 5},
            "etiquetas": {"bsonType": "array", "items": {"bsonType": "string"}},
            "embedding": _vector(512),
            "modelo": {"bsonType": "string"},
            "tipo_equipo": {"enum": TIPOS_EQUIPO},
            "categoria": {"bsonType": "string"},
            "origen": {"enum": ["sintetica", "fotografia"]},
        },
    },
    "usuarios": {
        "bsonType": "object",
        "required": ["codigo", "nombre", "rol", "correo"],
        "properties": {
            "codigo": {"bsonType": "string"},
            "nombre": {"bsonType": "string", "minLength": 2},
            "rol": {"enum": ["tecnico", "coordinador", "administrador"]},
            "correo": {"bsonType": "string", "pattern": "^[^@\\s]+@[^@\\s]+$"},
            "historial_consultas": {
                "bsonType": "array", "maxItems": 20,
                "items": {"bsonType": "object", "required": ["consulta_id", "texto", "fecha"],
                          "properties": {"consulta_id": {"bsonType": "objectId"}, "texto": {"bsonType": "string"},
                                         "fecha": {"bsonType": "date"}}},
            },
        },
    },
    "consultas": {
        "bsonType": "object",
        "required": ["pregunta", "tipo_busqueda", "fecha", "resultados"],
        "properties": {
            "usuario_id": {"bsonType": ["objectId", "null"]},
            "pregunta": {"bsonType": "string", "minLength": 2},
            "tipo_busqueda": {"enum": ["vectorial", "texto", "hibrida", "imagen_texto", "imagen_imagen", "rag", "experimento"]},
            "estrategia_chunking": {"enum": ESTRATEGIAS + [None]},
            "filtros": {"bsonType": "object"},
            "k": {"bsonType": "int", "minimum": 1},
            "resultados": {
                "bsonType": "array",
                "items": {"bsonType": "object", "required": ["posicion", "score"],
                          "properties": {"posicion": {"bsonType": "int"}, "score": {"bsonType": NUM},
                                         "chunk_id": {"bsonType": "objectId"}, "doc_id": {"bsonType": "objectId"},
                                         "imagen_id": {"bsonType": "objectId"}}},
            },
            "respuesta": {"bsonType": "string"},
            "modelo_llm": {"bsonType": "string"},
            "latencia_ms": {"bsonType": NUM},
            "fecha": {"bsonType": "date"},
        },
    },
    "evaluaciones": {
        "bsonType": "object",
        "required": ["consulta_id", "consulta_prueba", "estrategia_chunking", "k", "hit", "reciprocal_rank", "precision", "fecha"],
        "properties": {
            "consulta_id": {"bsonType": "objectId"},
            "consulta_prueba": {"bsonType": "string", "pattern": "^Q[0-9]{2}$"},
            "estrategia_chunking": {"enum": ESTRATEGIAS},
            "k": {"bsonType": "int"},
            "hit": {"bsonType": "bool"},
            "doc_hit": {"bsonType": "bool"},
            "reciprocal_rank": {"bsonType": NUM, "minimum": 0, "maximum": 1},
            "precision": {"bsonType": NUM, "minimum": 0, "maximum": 1},
            "fecha": {"bsonType": "date"},
        },
    },
}

# Índices B-tree / texto: (colección, campos, opciones)
INDICES = [
    ("documentos", [("codigo", ASCENDING)], {"name": "idx_codigo", "unique": True}),
    # Obligatorio compuesto. Regla ESR: igualdad (idioma) antes que rango/orden (fecha).
    ("documentos", [("idioma", ASCENDING), ("fecha", DESCENDING)], {"name": "idx_idioma_fecha"}),
    # Obligatorio de texto, en español y con más peso en el título.
    ("documentos", [("titulo", TEXT), ("contenido_texto", TEXT)],
     {"name": "idx_texto", "default_language": "spanish", "weights": {"titulo": 3, "contenido_texto": 1}}),
    # Incidentes de un equipo por categoría, del más reciente al más antiguo.
    ("documentos", [("equipo_id", ASCENDING), ("metadatos.categoria", ASCENDING), ("fecha", DESCENDING)], {"name": "idx_equipo_categoria"}),
    ("chunks", [("doc_id", ASCENDING), ("estrategia_chunking", ASCENDING), ("chunk_index", ASCENDING)], {"name": "idx_doc_chunk"}),
    ("imagenes", [("codigo", ASCENDING)], {"name": "idx_codigo", "unique": True}),
    ("imagenes", [("doc_id", ASCENDING)], {"name": "idx_doc"}),
    ("consultas", [("usuario_id", ASCENDING), ("fecha", DESCENDING)], {"name": "idx_usuario_fecha"}),
    ("evaluaciones", [("consulta_prueba", ASCENDING), ("estrategia_chunking", ASCENDING)], {"name": "idx_prueba_estrategia"}),
    ("equipos", [("codigo", ASCENDING)], {"name": "idx_codigo", "unique": True}),
    ("equipos", [("tipo", ASCENDING), ("marca", ASCENDING)], {"name": "idx_tipo_marca"}),
    ("usuarios", [("codigo", ASCENDING)], {"name": "idx_codigo", "unique": True}),
    ("usuarios", [("correo", ASCENDING)], {"name": "idx_correo", "unique": True}),
]

# Índices de Atlas Vector Search. Los filtros deben existir en la misma colección que se indexa.
VECTOR_INDEX_CHUNKS = {
    "fields": [
        {"type": "vector", "path": "embedding", "numDimensions": 384, "similarity": "cosine"},
        {"type": "filter", "path": "estrategia_chunking"},
        {"type": "filter", "path": "idioma"},
        {"type": "filter", "path": "tipo_documento"},
        {"type": "filter", "path": "tipo_equipo"},
        {"type": "filter", "path": "marca"},
        {"type": "filter", "path": "categoria"},
        {"type": "filter", "path": "fecha"},
    ]
}
VECTOR_INDEX_IMAGENES = {
    "fields": [
        {"type": "vector", "path": "embedding", "numDimensions": 512, "similarity": "cosine"},
        {"type": "filter", "path": "tipo_equipo"},
        {"type": "filter", "path": "categoria"},
        {"type": "filter", "path": "origen"},
    ]
}

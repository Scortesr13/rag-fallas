"""Modelos de embeddings. Se cargan la primera vez que se usan (la descarga inicial tarda unos minutos).

- Texto: intfloat/multilingual-e5-small (384 dim). Exige prefijos "query: " y "passage: ".
- Imágenes: CLIP ViT-B/32 (512 dim). Las consultas de texto para imágenes usan el
  codificador multilingüe alineado con CLIP, así una descripción en español queda en el
  mismo espacio vectorial que las imágenes.
"""
from functools import lru_cache

from app import config


@lru_cache
def _text_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.TEXT_MODEL)


@lru_cache
def _clip_image_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.CLIP_IMAGE_MODEL)


@lru_cache
def _clip_text_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.CLIP_TEXT_MODEL)


def tokenizer():
    """Tokenizador del modelo de texto; el chunking fixed-size cuenta tokens con él."""
    return _text_model().tokenizer


def embed_passages(textos: list[str]) -> list[list[float]]:
    vecs = _text_model().encode([f"passage: {t}" for t in textos], normalize_embeddings=True,
                                batch_size=32, show_progress_bar=len(textos) > 64)
    return [[float(x) for x in v] for v in vecs]


def embed_query(texto: str) -> list[float]:
    v = _text_model().encode(f"query: {texto}", normalize_embeddings=True)
    return [float(x) for x in v]


def embed_images(rutas: list[str]) -> list[list[float]]:
    from PIL import Image
    imgs = [Image.open(r).convert("RGB") for r in rutas]
    vecs = _clip_image_model().encode(imgs, normalize_embeddings=True, batch_size=16)
    return [[float(x) for x in v] for v in vecs]


def embed_image_bytes(contenido: bytes) -> list[float]:
    import io
    from PIL import Image
    img = Image.open(io.BytesIO(contenido)).convert("RGB")
    v = _clip_image_model().encode(img, normalize_embeddings=True)
    return [float(x) for x in v]


def embed_text_for_images(texto: str) -> list[float]:
    v = _clip_text_model().encode(texto, normalize_embeddings=True)
    return [float(x) for x in v]

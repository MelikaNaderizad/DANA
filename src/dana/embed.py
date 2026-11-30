import os

from sentence_transformers import SentenceTransformer

MODEL_NAME = os.getenv("DANA_MODEL", "intfloat/multilingual-e5-small")


def prefixes(name: str = MODEL_NAME) -> tuple[str, str]:
    """(پیشوند سؤال، پیشوند سند). مدل‌های e5 پیشوند می‌خواهند، bge-m3 نه."""
    if "e5" in name.lower():
        return "query: ", "passage: "
    return "", ""


def load_model(name: str = MODEL_NAME) -> SentenceTransformer:
    return SentenceTransformer(name)


def model_dim(model: SentenceTransformer) -> int:
    """بُعد بردار خروجی مدل (e5-small: 384، e5-base: 768)."""
    return model.get_embedding_dimension()


def passage_text(chunk: dict) -> str:
    return prefixes()[1] + chunk["title"] + ". " + chunk["text"]


def embed_chunks(model, chunks: list[dict], batch_size: int = 32):
    texts = [passage_text(c) for c in chunks]
    return model.encode(
        texts,
        batch_size=batch_size,
        normalize_embeddings=True,
        show_progress_bar=True,
    )


def embed_query(model, query: str):
    return model.encode([prefixes()[0] + query], normalize_embeddings=True)[0]
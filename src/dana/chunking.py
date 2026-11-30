from dana.sentences import fa_sent_tokenize

def chunk_text(text: str, size: int = 500, overlap: int = 50) -> list[str]:
    if overlap >= size:
        raise ValueError("overlap باید کوچک‌تر از size باشد")

    step = size - overlap
    chunks = []
    start = 0
    while start < len(text):
        chunks.append(text[start:start + size])
        if start + size >= len(text):
            break
        start += step
    return chunks


def split_sentences(text: str) -> list[str]:
    sentences = []
    for paragraph in text.split("\n\n"):
        paragraph = paragraph.strip()
        if paragraph:
            sentences.extend(s.strip() for s in fa_sent_tokenize(paragraph) if s.strip())
    return sentences


def _joined_len(sentences: list[str]) -> int:
    return len(" ".join(sentences))


def chunk_sentences(sentences: list[str], size: int = 500, overlap_sents: int = 1) -> list[str]:
    chunks = []
    current = []
    for sent in sentences:
        if current and _joined_len(current + [sent]) > size:
            chunks.append(" ".join(current))
            carry = current[-overlap_sents:] if overlap_sents > 0 else []
            if _joined_len(carry + [sent]) > size:
                carry = []
            current = carry
        current.append(sent)
    if current:
        chunks.append(" ".join(current))
    return chunks


def chunk_article(article_id: int, article: dict, size: int = 500, overlap_sents: int = 1) -> list[dict]:
    sentences = split_sentences(article["text"])
    pieces = chunk_sentences(sentences, size, overlap_sents)
    return [
        {
            "article_id": article_id,
            "title": article["title"],
            "chunk_id": i,
            "text": piece,
        }
        for i, piece in enumerate(pieces)
    ]

def chunk_corpus(articles: list[dict], size: int = 800, overlap_sents: int = 1) -> list[dict]:
    all_chunks = []
    for article_id, article in enumerate(articles):
        all_chunks.extend(chunk_article(article_id, article, size, overlap_sents))
    for global_id, chunk in enumerate(all_chunks):
        chunk["id"] = global_id
    return all_chunks

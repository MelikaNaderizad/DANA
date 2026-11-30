import json
import sys

from dana.config import DATA_PROCESSED, DATA_RAW
from dana.data import load_squad
from dana.preprocess import normalize_text


def build_articles(data, limit=None):
    articles = []
    for article in data[:limit]:
        paragraphs = [p["context"] for p in article["paragraphs"]]
        text = normalize_text("\n\n".join(paragraphs))
        articles.append({"title": article["title"], "text": text})
    return articles


def main():
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None
    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)

    for name in ["train", "test"]:
        data = load_squad(DATA_RAW / f"{name}.json")
        articles = build_articles(data, limit)
        out_path = DATA_PROCESSED / f"{name}_articles.json"
        with open(out_path, "w", encoding="utf-8") as f:
            json.dump(articles, f, ensure_ascii=False, indent=1)
        print(f"{name}: {len(articles)} مقاله ذخیره شد در {out_path}")


if __name__ == "__main__":
    main()
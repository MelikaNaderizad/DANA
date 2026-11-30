import json


def load_squad(path):
    """فایل SQuAD را می‌خواند و لیست مقاله‌ها را برمی‌گرداند."""
    with open(path, encoding="utf-8") as f:
        return json.load(f)["data"]


def summarize(data):
    """آمار ساده از لیست مقاله‌ها."""
    contexts = []
    n_questions = 0
    n_impossible = 0

    for article in data:
        for para in article["paragraphs"]:
            contexts.append(para["context"])
            for qa in para["qas"]:
                n_questions += 1
                if qa.get("is_impossible", False): # سوالی ک جوابش در متن نیست
                    n_impossible += 1

    return {
        "articles": len(data),
        "unique_titles": len({a["title"] for a in data}),
        "paragraphs": len(contexts),
        "unique_paragraphs": len(set(contexts)),
        "questions": n_questions,
        "impossible_questions": n_impossible,
        "avg_context_chars": sum(len(c) for c in contexts) // len(contexts),
    }
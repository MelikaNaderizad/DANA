from hazm import Normalizer

_normalizer = Normalizer()


def normalize_text(text):
    return _normalizer.normalize(text)
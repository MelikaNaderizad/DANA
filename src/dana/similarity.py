import numpy as np


def cosine(x, y):
    """شباهت کسینوسی بین دو بردار؛ عددی بین ۱- و ۱."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)

    norm_x = np.linalg.norm(x)
    norm_y = np.linalg.norm(y)

    if norm_x == 0 or norm_y == 0:
        raise ValueError("کسینوس برای بردار صفر تعریف نشده است")

    return float(np.dot(x, y) / (norm_x * norm_y))
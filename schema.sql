CREATE EXTENSION IF NOT EXISTS vector;

-- Parent: چانک‌های ۸۰۰ کاراکتری (بدون embedding)
CREATE TABLE IF NOT EXISTS parents (
    id          INT PRIMARY KEY,          -- همون id داخل chunks.json
    article_id  INT  NOT NULL,
    title       TEXT NOT NULL,
    chunk_id    INT  NOT NULL,
    text        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS parents_article_idx ON parents (article_id, chunk_id);

-- Child: جمله‌ها (با embedding مدل e5-small = ۳۸۴ بعد)
CREATE TABLE IF NOT EXISTS children (
    id          BIGSERIAL PRIMARY KEY,
    parent_id   INT NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
    sent_index  INT NOT NULL,
    text        TEXT NOT NULL,
    embedding   vector(384) NOT NULL
);
CREATE INDEX IF NOT EXISTS children_parent_idx ON children (parent_id);
CREATE INDEX IF NOT EXISTS children_hnsw_idx
    ON children USING hnsw (embedding vector_cosine_ops);
-- بردار هر parent = میانگین بردار child هایش
CREATE TABLE IF NOT EXISTS parent_vector (
    parent_id  INT PRIMARY KEY REFERENCES parents(id) ON DELETE CASCADE,
    embedding  vector(384) NOT NULL
);

-- یال بین دو parent؛ w = شباهت کسینوسی. هر جفت فقط یک بار (p1 < p2)
CREATE TABLE IF NOT EXISTS parent_edges (
    p1  INT  NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
    p2  INT  NOT NULL REFERENCES parents(id) ON DELETE CASCADE,
    w   REAL NOT NULL,
    PRIMARY KEY (p1, p2),
    CHECK (p1 < p2)
);
CREATE INDEX IF NOT EXISTS parent_edges_p2_idx ON parent_edges (p2);
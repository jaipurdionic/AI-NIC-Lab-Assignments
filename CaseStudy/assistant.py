"""
Offline "e-Office & GFR" Policy Assistant (AI_NIC Case Study)
==============================================================
- CPU-only, poori tarah offline. Koi external API nahi.
- Embeddings: pehle local Ollama (nomic-embed-text, phir all-minilm)
  try hota hai (http://localhost:11434 — ye apne hi computer par hai,
  internet nahi). Ollama na mile to local TF-IDF vector banta hai,
  wo bhi bina internet ke, sirf Python ki standard library se.
- Jawab: Ollama ka halka model (llama3.2:1b) mile to usse, warna
  document ke sahi hisse ko hi jawab bana kar section ke saath deta hai.
- Jawab document mein na mile to exact line:
  "This information is not available in the provided circulars."
"""

import json
import math
import os
import re
import urllib.request
import urllib.error
from collections import Counter

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DOCS_DIR = os.path.join(BASE_DIR, "docs")
INDEX_PATH = os.path.join(BASE_DIR, "index", "vector_index.json")

OLLAMA_URL = "http://localhost:11434"
EMBED_MODELS = ["nomic-embed-text", "all-minilm"]
CHAT_MODEL = "llama3.2:1b"          # halka model, CPU par chalta hai
REFUSAL = "This information is not available in the provided circulars."
# Is score se neeche matlab: document mein jawab nahi mila -> mana karo.
# TF-IDF aur Ollama embedding ke scale alag hote hain, isliye do threshold.
THRESHOLD_TFIDF = 0.10
THRESHOLD_OLLAMA = 0.45

STOPWORDS = {
    "kya", "hai", "hain", "ho", "hoga", "hogi", "ka", "ki", "ke", "ko",
    "se", "mein", "me", "par", "aur", "ya", "to", "bhi", "na", "nahi",
    "kab", "kahan", "kaha", "kaise", "kyon", "kyun", "jo", "use", "ye",
    "wo", "ek", "the", "a", "an", "is", "are", "of", "to", "in", "on",
    "for", "and", "or", "what", "when", "where", "how", "can", "be",
    "ja", "sakti", "sakta", "sakte", "chahiye", "dein", "dena", "liye",
}


# ---------------------------------------------------------------- documents
def load_chunks():
    """Har document ko section ke hisaab se chhote hisso (chunks) mein todo."""
    chunks = []
    for fname in sorted(os.listdir(DOCS_DIR)):
        if not fname.endswith(".txt"):
            continue
        with open(os.path.join(DOCS_DIR, fname), encoding="utf-8") as f:
            text = f.read()
        # "Section 1.2 — Noting" wale hisse alag karo
        parts = re.split(r"(?=Section\s+\d+\.\d+\s*[—-])", text)
        for part in parts:
            part = part.strip()
            m = re.match(r"Section\s+(\d+\.\d+)\s*[—-]\s*(.+)", part, re.DOTALL)
            if not m:
                continue  # upar wali sample-jaankari wali line chhod do
            section, rest = m.group(1), m.group(2).strip()
            title, _, body = rest.partition("\n")
            chunks.append({
                "source": fname,
                "section": section,
                "title": title.strip(),
                "text": body.strip(),
            })
    return chunks


# ---------------------------------------------------------------- embeddings
def ollama_embed(text):
    """Local Ollama se embedding lo. Na mile to None (fallback chalega)."""
    for model in EMBED_MODELS:
        try:
            req = urllib.request.Request(
                OLLAMA_URL + "/api/embeddings",
                data=json.dumps({"model": model, "prompt": text}).encode(),
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(req, timeout=10) as r:
                vec = json.loads(r.read())["embedding"]
            return vec, model
        except Exception:
            continue
    return None, None


def tokenize(text):
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w for w in words if w not in STOPWORDS and len(w) > 1]


class TfidfEmbedder:
    """Bina internet, bina kisi library ke TF-IDF vector banata hai."""

    def __init__(self):
        self.vocab = {}
        self.idf = []

    def fit(self, texts):
        docs = [tokenize(t) for t in texts]
        df = Counter()
        for d in docs:
            df.update(set(d))
        self.vocab = {w: i for i, w in enumerate(sorted(df))}
        n = len(docs)
        self.idf = [0.0] * len(self.vocab)
        for w, i in self.vocab.items():
            self.idf[i] = math.log((1 + n) / (1 + df[w])) + 1.0
        return [self.transform_tokens(d) for d in docs]

    def transform_tokens(self, tokens):
        vec = [0.0] * len(self.vocab)
        for w, c in Counter(tokens).items():
            if w in self.vocab:
                i = self.vocab[w]
                vec[i] = (1 + math.log(c)) * self.idf[i]
        return vec

    def transform(self, text):
        return self.transform_tokens(tokenize(text))


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(y * y for y in b))
    return dot / (na * nb) if na and nb else 0.0


# ---------------------------------------------------------------- index
def build_index():
    """Documents padho, vector banao, index/ folder mein disk par save karo."""
    chunks = load_chunks()
    texts = [f"Section {c['section']} {c['title']}. {c['text']}" for c in chunks]

    vec, model = ollama_embed(texts[0])
    if vec is not None:
        method = f"ollama:{model}"
        vectors = [vec] + [ollama_embed(t)[0] for t in texts[1:]]
        extra = {}
    else:
        method = "tfidf-local (Ollama nahi mila, offline fallback)"
        emb = TfidfEmbedder()
        vectors = emb.fit(texts)
        extra = {"vocab": emb.vocab, "idf": emb.idf}

    os.makedirs(os.path.dirname(INDEX_PATH), exist_ok=True)
    with open(INDEX_PATH, "w", encoding="utf-8") as f:
        json.dump({"method": method, "chunks": chunks,
                   "vectors": vectors, **extra}, f, ensure_ascii=False)
    print(f"Index ban gaya: {len(chunks)} section, method = {method}")
    print(f"Save hua: {INDEX_PATH}")
    return method


def load_index():
    if not os.path.exists(INDEX_PATH):
        build_index()
    with open(INDEX_PATH, encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------- jawab
def retrieve(question, index, top_k=2):
    """Sawal ka vector banao aur sabse milta-julta section dhundho."""
    if index["method"].startswith("ollama"):
        qvec, _ = ollama_embed(question)
        if qvec is None:
            return []
        threshold = THRESHOLD_OLLAMA
    else:
        emb = TfidfEmbedder()
        emb.vocab, emb.idf = index["vocab"], index["idf"]
        qvec = emb.transform(question)
        threshold = THRESHOLD_TFIDF
    scored = [(cosine(qvec, v), c)
              for v, c in zip(index["vectors"], index["chunks"])]
    scored.sort(key=lambda x: x[0], reverse=True)
    return [(s, c) for s, c in scored[:top_k] if s >= threshold]


def ollama_answer(question, chunk):
    """Local Ollama model se jawab banao. Model na mile to None."""
    prompt = (
        "Tum ek policy assistant ho. Sirf neeche diye gaye document hisse se "
        "jawab do, bahar ki jaankari mat jodo. Jawab 2-3 line mein saral "
        "bhasha mein do.\n\n"
        f"Document hissa (Section {chunk['section']} — {chunk['title']}):\n"
        f"{chunk['text']}\n\nSawal: {question}\nJawab:"
    )
    try:
        req = urllib.request.Request(
            OLLAMA_URL + "/api/generate",
            data=json.dumps({"model": CHAT_MODEL, "prompt": prompt,
                             "stream": False}).encode(),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read())["response"].strip()
    except Exception:
        return None


def ask(question, index=None):
    """Sawal ka jawab section citation ke saath, ya exact mana wali line."""
    index = index or load_index()
    hits = retrieve(question, index)
    if not hits:
        return REFUSAL
    score, chunk = hits[0]
    answer = ollama_answer(question, chunk)
    if not answer:  # model nahi mila -> document ka hissa hi jawab hai
        answer = chunk["text"]
    citation = (f"(Source: {chunk['source']}, "
                f"Section {chunk['section']} — {chunk['title']})")
    return f"{answer}\n{citation}"


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "build":
        build_index()
    elif len(sys.argv) > 2 and sys.argv[1] == "ask":
        print(ask(" ".join(sys.argv[2:])))
    else:
        print('Use: python3 assistant.py build')
        print('     python3 assistant.py ask "Payment kab hoga?"')

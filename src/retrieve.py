"""Chunk the shop documents and rank chunks with BM25. Pure standard library."""
import math
import pathlib
import re
from collections import Counter

import dense

from text import expand, is_arabic, tokens

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"
K1, B = 1.4, 0.75


def load_chunks():
    """Luvira passages come from corpus/chunks.jsonl; fall back to markdown docs if absent."""
    jsonl = ROOT / "corpus" / "chunks.jsonl"
    if jsonl.exists():
        import json as _json
        chunks = []
        for line in jsonl.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            c = _json.loads(line)
            c["tokens"] = tokens(c["section"] + " " + c["section"] + " " + c["title"] + " " + c["text"])
            c["doc"] = c.get("kind", "page")
            chunks.append(c)
        return chunks
    chunks = []
    for path in sorted(DOCS.glob("*.md")):
        text = path.read_text(encoding="utf-8")
        english, _, arabic = text.partition("\n---\n")
        for part, lang in ((english, "en"), (arabic, "ar")):
            if not part.strip():
                continue
            title = ""
            section = ""
            body = []
            for line in part.splitlines():
                if line.startswith("# "):
                    title = line[2:].strip()
                elif line.startswith("## "):
                    if section and body:
                        chunks.append(_chunk(path.stem, title, section, "\n".join(body), lang))
                    section, body = line[3:].strip(), []
                elif line.strip():
                    body.append(line.strip())
            if section and body:
                chunks.append(_chunk(path.stem, title, section, "\n".join(body), lang))
    return chunks


def _chunk(doc, title, section, body, lang):
    clean = re.sub(r"\*\*", "", body)
    return {"doc": doc, "title": title, "section": section, "text": clean, "lang": lang,
            "tokens": tokens(section + " " + section + " " + title + " " + clean)}


class Index:
    def __init__(self, chunks=None):
        self.chunks = chunks if chunks is not None else load_chunks()
        self.df = Counter()
        for c in self.chunks:
            self.df.update(set(c["tokens"]))
        self.n = len(self.chunks)
        self.avgdl = sum(len(c["tokens"]) for c in self.chunks) / max(self.n, 1)
        self.tf = [Counter(c["tokens"]) for c in self.chunks]
        self._matrix = None
        self._matrix_loaded = False

    def dense_matrix(self):
        if not self._matrix_loaded:
            self._matrix_loaded = True
            if dense.available():
                self._matrix = dense.chunk_matrix(self.chunks)
        return self._matrix

    def hybrid_search(self, query, k=4, lang=None, rrf_k=60):
        """BM25 and dense rankings fused with reciprocal rank fusion, so neither has to win outright."""
        lexical = self.search(query, k=len(self.chunks), lang=lang)
        matrix = self.dense_matrix()
        fused = {}
        for rank, (_, chunk) in enumerate(lexical):
            i = self.chunks.index(chunk)
            fused[i] = fused.get(i, 0.0) + 1.0 / (rrf_k + rank + 1)
        if matrix is not None:
            for rank, i in enumerate(dense.ranking(query, self.chunks, matrix, lang=lang)[:len(self.chunks)]):
                fused[i] = fused.get(i, 0.0) + 1.0 / (rrf_k + rank + 1)
        ordered = sorted(fused.items(), key=lambda kv: -kv[1])
        return [(score, self.chunks[i]) for i, score in ordered[:k]]

    def idf(self, term):
        return math.log(1 + (self.n - self.df[term] + 0.5) / (self.df[term] + 0.5))

    def search(self, query, k=3, lang=None):
        q = tokens(query)
        if not q:
            return []
        scored = []
        for i, chunk in enumerate(self.chunks):
            if lang and chunk["lang"] != lang:
                continue
            score = 0.0
            dl = len(chunk["tokens"]) or 1
            for term in q:
                variants = expand(term)
                best = 0.0
                for v in variants:
                    f = self.tf[i].get(v, 0)
                    if not f:
                        continue
                    idf = self.idf(v)
                    best = max(best, idf * (f * (K1 + 1)) / (f + K1 * (1 - B + B * dl / self.avgdl)))
                score += best
            if score > 0:
                scored.append((score / math.sqrt(len(q)), chunk))
        scored.sort(key=lambda s: -s[0])
        return scored[:k]

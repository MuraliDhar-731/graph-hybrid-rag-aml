"""Evidence-first graph retrieval with deterministic, local hybrid text search."""

from collections import Counter, deque
from dataclasses import asdict, dataclass
from hashlib import blake2b
from math import log, sqrt
from pathlib import Path
import json
import re


_DATA = Path(__file__).resolve().parent
_STOP = frozenset("a an and are as at be by for from has have how in is it of on or that the to was were what when which with".split())


def tokens(text: str) -> list[str]:
    return [w for w in re.findall(r"[a-z0-9]+", text.lower()) if w not in _STOP]


def vector(text: str, dimensions: int = 256) -> list[float]:
    """Signed hashing of character trigrams; not a pretrained semantic model."""
    if dimensions < 1:
        raise ValueError("dimensions must be positive")
    v = [0.0] * dimensions
    for word in tokens(text):
        padded = f"^{word}$"
        for i in range(len(padded) - 2):
            digest = blake2b(padded[i:i+3].encode(), digest_size=8).digest()
            bucket = int.from_bytes(digest, "big") % dimensions
            v[bucket] += -1 if digest[0] & 1 else 1
    norm = sqrt(sum(x*x for x in v))
    return [x/norm for x in v] if norm else v


@dataclass(frozen=True)
class Hit:
    document_id: str
    title: str
    text: str
    score: float
    sparse_score: float
    dense_score: float


class PolicyIndex:
    def __init__(self, documents: list[dict]):
        self.documents = documents
        self.term_counts = [Counter(tokens(d["title"] + " " + d["text"])) for d in documents]
        self.lengths = [sum(c.values()) for c in self.term_counts]
        self.avg_length = sum(self.lengths) / max(1, len(self.lengths))
        self.vectors = [vector(d["title"] + " " + d["text"]) for d in documents]
        self.df = Counter(w for c in self.term_counts for w in c)

    def search(self, query: str, limit: int = 3) -> list[Hit]:
        if not tokens(query) or limit < 1:
            return []
        qvec = vector(query)
        sparse = []
        for counts, length in zip(self.term_counts, self.lengths):
            value = 0.0
            for term in set(tokens(query)):
                tf = counts[term]
                if tf:
                    idf = log(1 + (len(self.documents) - self.df[term] + .5) / (self.df[term] + .5))
                    value += idf * (tf * 2.2) / (tf + 1.2 * (.25 + .75 * length / self.avg_length))
            sparse.append(value)
        maxima = max(sparse, default=0)
        hits = []
        for doc, raw, dv in zip(self.documents, sparse, self.vectors):
            lexical = raw / maxima if maxima else 0
            dense = max(0, sum(a*b for a, b in zip(qvec, dv)))
            score = .65 * lexical + .35 * dense
            # Suppress accidental trigram collisions unsupported by exact query terms.
            if raw > 0:
                hits.append(Hit(doc["id"], doc["title"], doc["text"], round(score, 6),
                                round(lexical, 6), round(dense, 6)))
        return sorted(hits, key=lambda h: (-h.score, h.document_id))[:limit]


class Graph:
    def __init__(self, data: dict):
        self.entities = {item["id"]: item for item in data["entities"]}
        self.adjacency = {key: [] for key in self.entities}
        for edge in data["edges"]:
            self.adjacency[edge["source"]].append((edge["target"], edge))
            self.adjacency[edge["target"]].append((edge["source"], edge))

    def neighborhood(self, entity_id: str, max_hops: int = 4) -> list[dict]:
        if entity_id not in self.entities:
            raise KeyError(entity_id)
        if not 1 <= max_hops <= 4:
            raise ValueError("max_hops must be 1–4")
        queue = deque([(entity_id, [])])
        seen = {entity_id}
        result = []
        while queue:
            node, path = queue.popleft()
            if len(path) == max_hops:
                continue
            for neighbor, edge in sorted(self.adjacency[node], key=lambda pair: (pair[0], pair[1]["id"])):
                if neighbor in seen:
                    continue
                seen.add(neighbor)
                new_path = path + [dict(edge)]
                result.append({"entity": self.entities[neighbor], "hops": len(new_path),
                               "path": new_path})
                queue.append((neighbor, new_path))
        return result


class InvestigationEngine:
    def __init__(self, data_dir: Path = _DATA):
        self.graph = Graph(json.loads((data_dir / "graph.json").read_text(encoding="utf-8")))
        self.policies = PolicyIndex(json.loads((data_dir / "policies.json").read_text(encoding="utf-8")))

    def investigate(self, entity_id: str, query: str, max_hops: int = 4) -> dict:
        graph_paths = self.graph.neighborhood(entity_id, max_hops)
        references = [p for p in graph_paths if p["entity"]["kind"] == "alert_reference"]
        grounded_query = query + (" alert reference provenance" if references else "")
        # Retrieve policies based on the question and the graph observation.
        policies = self.policies.search(grounded_query)
        evidence = [f'{p["entity"]["id"]} via ' + " → ".join(edge["id"] for edge in p["path"])
                    for p in references]
        if references:
            summary = "Synthetic alert reference reachable: " + "; ".join(evidence) + ". Verify source records; the connection alone does not establish wrongdoing."
        else:
            summary = "No synthetic alert reference found within the requested graph radius. This limited search does not establish that the entity is safe."
        return {"entity_id": entity_id, "query": query, "max_hops": max_hops,
                "status": "analyst_review" if references else "no_reference_found",
                "summary": summary,
                "graph_paths": graph_paths,
                "policy_evidence": [asdict(hit) for hit in policies],
                "limitations": "Fictional data and illustrative policy notes only. No legal guidance, real-world risk assessment, or automatic adverse decision."}

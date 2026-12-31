"""FastAPI adapter for the offline investigation engine."""
from fastapi import FastAPI, HTTPException, Query
from engine import InvestigationEngine
from dataclasses import asdict

app = FastAPI(title="Graph Hybrid RAG — AML Analyst Demo", version="0.1.0",
              description="Synthetic evidence retrieval. Local demo only; no production authentication.")
engine = InvestigationEngine()


@app.get("/health")
def health():
    return {"status": "ok", "dataset": "synthetic", "retrieval": "bm25+hashed-trigrams"}


@app.get("/entities")
def entities():
    return list(engine.graph.entities.values())


@app.get("/policies/search")
def search(q: str = Query(min_length=1, max_length=300),
           limit: int = Query(default=3, ge=1, le=5)):
    return [asdict(hit) for hit in engine.policies.search(q, limit)]


@app.get("/investigate/{entity_id}")
def investigate(entity_id: str, q: str = Query(default="What evidence requires analyst review?", min_length=1, max_length=300),
                max_hops: int = Query(default=4, ge=1, le=4)):
    try:
        return engine.investigate(entity_id, q, max_hops)
    except KeyError:
        raise HTTPException(status_code=404, detail="Unknown synthetic entity") from None

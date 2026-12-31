# Graph-Driven Hybrid RAG for AML & Transactional Fraud Detection

A reproducible, AI-assisted portfolio demonstration of Muralidhar Kolimali's graph-driven compliance investigation project concept. This public implementation uses entirely synthetic entities, relationships and illustrative internal review notes. It is not original workplace source code, a production compliance engine, a regulatory policy corpus or a claim of measured production performance.

## What it demonstrates

- Bounded breadth-first traversal of account, organization and alert-reference relationships, returning a shortest path with source-record identifiers for each reached node.
- Hybrid retrieval using BM25 lexical scoring and normalized, deterministic character-trigram feature-hashing vectors. Both scores are returned; candidate documents must have some lexical evidence to avoid collision-driven results.
- Graph-aware policy retrieval: evidence of a synthetic alert reference augments the analyst’s search.
- Evidence-grounded, templated analyst summaries. No external LLM, API key, model download or vector service is required.
- FastAPI endpoints with input validation and an interactive OpenAPI UI.

## Quick start: Python 3.10+

The CLI only needs Python, including on an offline computer:

```bash
python demo.py --entity A001 --query "What evidence requires review?"
python demo.py --entity A004 --query "data minimization"
```

The first case reaches a fictional alert reference via four graph edges; the second reaches none in its component. Neither finding is a conclusion about wrongdoing.

## REST API

Install the dependencies once (Internet access for initial package installation), then run locally without network access, paid services or API credentials:

```bash
python -m venv .venv
# macOS/Linux
source .venv/bin/activate
# Windows PowerShell: .venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn api:app --host 127.0.0.1 --port 8000
```

Open [interactive API documentation](http://127.0.0.1:8000/docs).

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/entities
curl 'http://127.0.0.1:8000/investigate/A001?q=analyst%20review&max_hops=4'
curl 'http://127.0.0.1:8000/policies/search?q=data%20minimization&limit=3'
```

The service returns explicit graph evidence, policy document IDs/text, component retrieval scores and a human-review reminder. Unknown entities produce HTTP 404; invalid radius and limit produce HTTP 422.

## Architecture

```mermaid
flowchart LR
    Q[Analyst query] --> G[Bounded graph traversal]
    D[(Synthetic graph fixture)] --> G
    G --> H[Graph-aware query]
    Q --> H
    H --> S[BM25 and hashed-vector search]
    P[(Illustrative policy notes)] --> S
    S --> E[Evidence bundle]
    G --> E
    E --> A[Templated analyst summary]
```

The public implementation uses in-memory graph and vector indexes for portability and repeatability. Neo4j and Milvus are relevant to the broader portfolio architecture, but their integration is **not included** or claimed here. In an enterprise deployment, those services could replace the two retrieval adapters, subject to access controls, data lineage, scale testing and formal model/governance reviews. This repository does not claim OAuth2, LangChain, or any proprietary data integration.

## Test

```bash
python -m unittest discover -s . -v
```

To test offline core only, without FastAPI installed:

```bash
python -m unittest discover -s . -p test_engine.py -v
```

## Container

```bash
docker build -t graph-aml-demo .
docker run --rm -p 127.0.0.1:8000:8000 graph-aml-demo
```

This binds the API to localhost; the demonstration does not implement production authentication.

## Responsible use and provenance

All entity IDs, transactions and policy notes are fictional and included in `graph.json` and `policies.json`. The policy notes illustrate evidence preservation, data minimization, identity verification and human review; they are not legal requirements. No personal or customer records, employer code, secret credentials or production infrastructure are included. The demo illustrates evidence retrieval, not a sanctions-screening, risk scoring or automatic decision system. Feature-hashing is not a pretrained embedding model, and this tiny fixture is not suitable for performance benchmarking or real-world conclusions.

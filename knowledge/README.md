# Tenant-Scoped Semantic Knowledge Search

The backend supports semantic document search using PostgreSQL with pgvector. Documents are split into overlapping chunks, embedded with OpenAI's `text-embedding-3-small` by default, and stored with source metadata for citations.

## Configuration

For local development, `KNOWLEDGE_BACKEND=synthetic` keeps the built-in fixtures. To use vectors, configure:

```dotenv
KNOWLEDGE_BACKEND=pgvector
DATABASE_URL=postgresql://user:password@localhost:5432/voive
OPENAI_API_KEY=...
EMBEDDING_MODEL=text-embedding-3-small
VECTOR_DIMENSIONS=1536
KNOWLEDGE_MIN_SIMILARITY=0.20
```

The PostgreSQL server must provide the pgvector extension. Docker Compose uses a pgvector-enabled PostgreSQL 15 image. Application startup creates the extension (when permitted), tables, and a cosine HNSW index. Existing deployments should introduce the schema through an Alembic migration before enabling the feature.

For a manually started local app, run `python scripts/init_db.py` after setting `DATABASE_URL` and before using the vector API.

## Ingest Markdown

Markdown files can use a top-level heading as their title. The source ID is derived from the filename stem.

```bash
python scripts/ingest_knowledge.py \
  --tenant-id your-tenant-id \
  --source knowledge/kb_articles/your-tenant
```

The script accepts one Markdown file or recursively processes a directory. Re-ingesting a source replaces its chunks for that tenant.

## API

- `POST /api/v1/knowledge/documents` — index or replace a document. JSON fields: `source_id`, `title`, `content`, optional `language` and `metadata`.
- `GET /api/v1/knowledge/search?query=...&limit=5` — return nearest chunks with similarity and citation metadata.
- `DELETE /api/v1/knowledge/documents/{source_id}` — delete a document and its chunks.

Example search:

```bash
curl "http://localhost:8000/api/v1/knowledge/search?query=tire%20pressure&limit=5" \
  -H "X-Tenant-ID: your-tenant-id" \
  -H "X-API-Key: your-tenant-api-key"
```

Tenant identity is taken from authenticated middleware, never from a request body. The API returns source IDs and chunk hashes so callers can trace generated answers back to their source documents. Search uses cosine similarity; tune `KNOWLEDGE_MIN_SIMILARITY` against representative queries and labeled relevance examples.

## Python

```python
from knowledge.service import search_facts

facts = search_facts(tenant_id="your-tenant-id", query="tire pressure", limit=5)
```

## Scaling note

pgvector provides a practical first vector-search backend within the existing PostgreSQL service. At high tenant counts or vector volumes, measure filtered-search recall and latency, then consider tenant cohort partitioning, read replicas, a dedicated vector service, or managed vector infrastructure. A million registered tenants does not itself imply a million simultaneous searches; capacity planning should use query rate, corpus size, concurrency, and latency targets.

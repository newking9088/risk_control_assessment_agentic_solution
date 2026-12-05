# ADR 005 — Category-based chunk selection before vector retrieval

**Status:** Accepted (revisit when assessments span many or large documents)

## Context

Step 1 summarizes an uploaded business-process document. A typical input is a single document of a few pages. Earlier design material described an embedding and vector-search pipeline, but the implemented system does not need one for this input size.

## Decision

Split extracted text with a sliding-window chunker (1,500 characters, 200 overlap), tag chunks by category, and have each extractor read a bounded set of chunks selected by category and order (`select_ao_chunks`). Embeddings and vector search are **not** used. The database image still ships pgvector, and `document_chunks` keeps an embedding column, so retrieval can be added without a migration of the stack.

## Rationale

- **Simple and reproducible:** the same document always produces the same context.
- **No embedding model dependency:** smaller install, faster startup, no model download.
- **Adequate for the input size:** the whole relevant document fits in a handful of chunks.

## Trade-offs

- Poor fit for large, multi-document, or unstructured inputs where relevance is not tied to category.
- No semantic search over previously uploaded material.

## Alternatives considered

**pgvector semantic retrieval:** the right choice for large corpora; listed on the roadmap and deferred until the inputs justify the added moving parts.
**Send the entire document:** risks context limits and higher cost for longer documents.

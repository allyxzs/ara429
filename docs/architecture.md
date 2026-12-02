# Architecture

RepoDNA is organized as a source analyzer and an interactive exploration studio.

```mermaid
flowchart LR
  A[Source repository] --> B[Tree-sitter scanner]
  B --> C[Repository profile JSON]
  C --> D[CLI reports and comparison]
  C --> E[Neo4j graph]
  E --> F[RepoDNA Studio]
```

The scanner walks supported source files, parses syntax trees, extracts symbols and import references, and derives module health indicators. It skips generated folders and caps per-file parsing to keep scans predictable. A fingerprint based on source hashes identifies a repository snapshot.

The current Studio is a polished interactive dashboard seeded with a representative profile. Its navigation, filters, scan interactions, command palette, module-health table, architecture graph, and score trend work as a front-end prototype. Connecting the scanner's JSON endpoint to the dashboard is the next integration milestone.

## Health model

Risk combines TODO/FIXME markers, structural complexity, and missing nearby tests. It is a review signal, not a quality verdict. The architecture score summarizes module risk and TODO density. Module status is classified as healthy, watch, or review.

## Graph model

Neo4j stores `Repository` and `Module` nodes. `Repository -[:CONTAINS]-> Module` records membership, and `Module -[:DEPENDS_ON]-> Module` represents detected local relationships. Credentials are read from environment variables.

## Supported parsers

Python, JavaScript, JSX, TypeScript, TSX, Java, Go, Rust, Ruby, C, C++, C#, PHP, Swift, and Kotlin through Tree-sitter language grammars.

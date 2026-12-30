# Architecture

```mermaid
flowchart LR
UI[React and TypeScript] -->|same origin| API[FastAPI]
API --> S[SQLAlchemy storage]
S --> D[(SQLite or PostgreSQL)]
API --> I[SQL queue and extraction worker]
I --> S
API --> A[Bounded tool executor]
A --> R[Scoped retrieval]
A --> P[Assessment and scheduling]
A --> C[Catalog ranking]
A --> G[Optional Groq]
A -->|events| UI
```

Accounts, hashed session tokens and owner-scoped records live in four SQL tables including the upload queue. Documents contain extracted passages. By default the queue holds the input until completion. A private bucket can store temporary inputs. See the lifecycle requirements in operations.md. Turn records contain an answer, excerpts, actions, timing and links to generated practice items. Deleting an item does not erase derived items.

The frontend enters through frontend/src/main.tsx. Access, practice, answers, comparison, evaluation and the streaming client live in separate modules. The current workspace fetches the full account state and filters it locally. Paginate the history and normalize assessment tables before scaling.

The original backend/agent.py, cache.py and observability.py are legacy modules outside the active request path. The optional semantic adapter imports model factories from rag.py. Use main:app for v2.

# Agent execution

POST /api/run accepts a question, document IDs, thread, mode, assessment controls and constraints. An empty document selection searches the current account's library. Auto mode asks Groq to select allowed functions when configured. Local keyword routing handles unavailable planning. Explicit modes skip the routing call.

The server deduplicates chosen tools, limits execution to five actions, checks elapsed time between actions and retries provider requests at most once. It filters sources by ownership before retrieval. Tool parameters come from validated input and local extraction. Model output cannot name an arbitrary Python function or access another user's storage.

The stream emits run_started, progress, retrieval_started, sources, tool_started, token, tool_completed, optional verification, usage and done or error. Text is buffered to line boundaries before validation. A turn can include several provider calls. No second answer request is needed to fetch sources.

The execution plan is selected up front. Diagnostic results affect subsequent plans through stored missed topics. A user must finish a quiz and choose the revision action to incorporate new mistakes. Stop cancels the client request. Previously committed tool writes can remain.


Requests have stable IDs and a database lease. The Ask Milo screen offers Resume task for interrupted work. A saved quiz, deck or plan with that request ID is reused at the next matching action. Completed runs return their saved answer. Concurrent claims are rejected. Unexpected process death requires waiting ten minutes before reclaiming the run. Recovery can invoke the planner again and incomplete answer generation starts over.

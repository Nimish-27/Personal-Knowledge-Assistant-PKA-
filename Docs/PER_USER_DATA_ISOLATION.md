# Per-User Data Isolation

## Storage and service ownership

- Uploaded files are stored under `data/users/<user_id>/knowledge_base`.
- Each account has its own vector database under `data/users/<user_id>/vector_db`.
- The backend keeps separate assistant and document-dispatcher instances per authenticated user. Query-cache entries are namespaced by user ID.
- Chat history is stored in SQLite with a composite `(user_id, session_id)` key.

## Authorization behavior

The backend derives the user ID from the authenticated session cookie. Uploads and chat-history operations use that identity; callers cannot select another user's ID as an authorization mechanism. Guessing or changing a user or session ID therefore does not grant access to another account's files or conversations. An inaccessible chat session is returned as not found within the current user's scope.

## Isolation boundary

This is application-level isolation on a shared backend and storage host. It does not provide a separate operating-system account, process, or machine for each application user.

The root `README.md` describes private account knowledge bases at a high level. This document records the storage layout and ownership checks in more detail.

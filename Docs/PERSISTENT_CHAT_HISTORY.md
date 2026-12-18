# Persistent Chat History

- Chat sessions are saved in SQLite and remain associated with the account that owns them.
- List, retrieve, update, and delete operations are scoped to the authenticated user.
- Existing browser-only chat history is migrated to the signed-in account when the dashboard loads.
- A stale or inaccessible session ID returns 404 in the current user's scope; it does not indicate that another user's chat was exposed.

The root `README.md` describes persistent, per-account chat history. This document explains the ownership and stale-session behavior.

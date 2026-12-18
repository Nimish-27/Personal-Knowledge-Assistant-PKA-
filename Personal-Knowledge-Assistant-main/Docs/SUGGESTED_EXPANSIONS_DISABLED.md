# Suggested Query Expansions Disabled

The suggested-expansions panel was removed from the chat composer. The page no longer debounces typed input to request suggestions, renders an expansions panel, or handles suggestion-specific keyboard and focus behavior.

The authenticated backend `POST /api/expand-query` route remains in the code, but the current frontend does not call it.

This document replaces the earlier guide to the removed frontend feature and records the current behavior.

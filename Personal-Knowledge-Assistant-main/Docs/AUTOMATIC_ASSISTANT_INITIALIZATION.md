# Automatic Assistant Initialization

## When initialization runs

- At backend startup, existing accounts are initialized in the background.
- Sign-up and email/password or Google sign-in schedule initialization after the authentication response.
- Initialization is idempotent and serialized per account. A failure for one account does not stop initialization for other accounts.

## Status and retry

- `GET /api/status` reports the signed-in user's `initialized`, `initializing`, and `initialization_error` state.
- `POST /api/initialize` explicitly retries initialization for the signed-in user.
- Chat requests return an error while the account is initializing or after initialization failed; they do not silently use an uninitialized assistant.

The root `README.md` describes automatic startup and sign-in initialization. This document adds operational details about per-user status and failure handling.

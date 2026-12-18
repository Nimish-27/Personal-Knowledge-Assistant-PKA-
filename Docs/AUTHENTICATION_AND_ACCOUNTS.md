# Authentication and Accounts

## Sign-in methods

- Users can create accounts and sign in with email and password.
- Google sign-in is optional and requires `GOOGLE_CLIENT_ID`.
- Passwords are stored as scrypt hashes. Session tokens are opaque, stored as hashes in the local SQLite authentication database, and sent in an HttpOnly cookie.
- Authenticated API requests resolve the account from that cookie; a client cannot select an account by submitting a user ID.

## Account management

- Signed-in users can update their display name and email.
- Account deletion requires the user to confirm their email address. It removes the account's stored documents, vector data, cache entries, chat history, and account record, then expires the session cookie.

## Relevant endpoints

```text
POST /api/auth/signup
POST /api/auth/login
POST /api/auth/google
GET  /api/auth/me
POST /api/auth/logout
PUT  /api/account
DELETE /api/account
```

Google sign-in setup and environment variables are documented in the root `README.md` and `INSTALLATION.md`. Account update and deletion behavior is described here in more detail.

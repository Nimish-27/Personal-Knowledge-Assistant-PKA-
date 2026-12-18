# Multi-Provider Chat and Rate Limits

## Provider selection

The chat composer supports **Auto**, **Cohere**, **Groq**, and **OpenAI**. Auto tries configured providers in Cohere, Groq, then OpenAI order. Explicit provider selections remain selected rather than silently switching providers.

## Application-side quotas

Redis enforces provider and per-user quotas atomically. Current application-side provider limits:

| Provider | Requests/minute | Calls/day | Calls/month | Estimated tokens/minute | Estimated tokens/day | Credit cost |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Cohere | 18 | 33 | 1,000 | — | — | 10 |
| Groq | 28 | 14,000 | — | 5,400 | 500,000 | 1 |
| OpenAI | 25 | 1,000 | — | 10,000 | — | 1 |

Each user is limited to 3 messages per minute. A shared daily credit budget is calculated from recently active users, from 20 credits down to a floor of 5. A Cohere request costs 10 credits; Groq and OpenAI cost 1 credit each.

These are application-side limits, not guarantees of the vendors' quotas. Unused credits are refunded after a failed provider call. An upstream rate-limit response temporarily blocks that provider; Auto mode can continue to another eligible provider.

## Redis requirement and status

Redis is required for model quota enforcement. If it is unavailable, quota checks fail closed and chat/model status can return HTTP 503. Setting `REDIS_ENABLED=false` does not permit unmetered chat.

`GET /api/models/status` returns configured-provider availability, retry information, and the current user's credit balance. The frontend refreshes this status periodically and disables providers reported unavailable.

The root `README.md` contains the provider limits and Redis requirement. This document consolidates the quota policy and failure behavior.

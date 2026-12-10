# Retry failed payment provider calls with exponential backoff

Language: php
Author: Ines

The provider has short blips of 503s and connection resets during their
deploys, and each one fails a checkout. This wraps our calls in
`RetryingPaymentClient`, which retries network errors and error responses
with exponential backoff capped at 5 seconds, and logs every failed attempt
so we can see blips in our dashboards. Retrying POST /charges is safe because
the provider deduplicates identical charge requests on their side.
`CurlTransport` is the production transport; tests use an in-memory fake.

## Context (interviewer only, not shown in the PR)

Used for every call to the card provider, including creating charges during checkout, where the shopper's browser waits on the response with a 30-second timeout. The transport's own timeout is 10 seconds per call.

If asked: the card provider sends Retry-After on 429 and 503 responses, and has asked us to respect it. The ticket's retry numbers were agreed with the provider.

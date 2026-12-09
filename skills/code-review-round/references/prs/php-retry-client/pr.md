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

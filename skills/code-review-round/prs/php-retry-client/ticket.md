# PAY-471: Retry transient failures on card provider calls

## Story
As the checkout service, we want transient failures from the card provider
retried with backoff, so that a short blip during a provider deploy does not
fail a shopper's payment.

## Acceptance criteria
- Network errors and 5xx responses are retried with exponential backoff, capped at 5 seconds between attempts.
- Defaults: 4 attempts in total and a first backoff of 250 ms, both overridable per environment.
- When a 429 or 503 response carries a `Retry-After` header, the next attempt waits at least that long.
- Each failed attempt is logged with method, path, status and attempt number.
- After the last attempt the caller gets an error naming the final status and the number of attempts.

## Out of scope
- A circuit breaker around the provider.
- Failing over to a backup provider.

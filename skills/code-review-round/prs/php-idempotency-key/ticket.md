# PAY-389: Idempotency-Key support on POST /payments

## Story
As a merchant integrating POST /payments, I want to retry a timed-out request
with the same `Idempotency-Key` and get the original payment back, so that a
retry never charges my customer twice.

## Acceptance criteria
- POST /payments accepts an `Idempotency-Key` header of 1 to 64 characters.
- A request whose key matches a payment created in the last 24 hours returns that payment with 200 instead of creating a new one.
- Once 24 hours have passed, a key can be used again and creates a new payment (201).
- Two requests that arrive at the same time with the same key result in exactly one payment.
- `reference` is optional and at most 35 characters, so it fits the bank statement descriptor.

## Out of scope
- Idempotency on refund and capture endpoints (separate ticket).
- Changing a stored payment from a replayed request.

# Make POST /payments idempotent with an Idempotency-Key

Language: php
Author: Priya

Mobile clients retry payment creation when the network drops, and we have
seen duplicate payments in support tickets. This adds `IdempotentPaymentCreator`,
which looks up the `Idempotency-Key` before inserting and returns the stored
payment on a replay, with `replayed` so the controller can answer 200 vs 201.
The lookup and the insert are effectively atomic because PDO runs in autocommit
mode, so two concurrent requests with the same key cannot both insert.
There is an index on `idempotency_key` so the lookup stays fast.
Tests use in-memory SQLite with the real migration.

## Context (interviewer only, not shown in the PR)

POST /payments is called by merchants' servers and by plugins that retry on timeouts, so the same request can arrive twice within milliseconds. Each merchant sends its own keys; keys are kept for 24 hours.

If asked: merchants may reuse a key after the 24-hour window for a new payment, and expect a new payment when they do. References go to a bank transfer field with a fixed length, as the ticket says.

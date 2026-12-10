# PAY-455: Verify signatures on incoming payment webhooks

## Story
As the payments platform, we want to act on a payment webhook only when the
provider really sent it, so that nobody who finds the endpoint can forge a
status change on a payment.

## Acceptance criteria
- Every request is verified as HMAC-SHA256 over `<t>.<raw body>`, keyed with the endpoint secret, against the signature header.
- Requests that fail verification get a 401 and the event is not processed.
- While the provider rotates the endpoint secret, the header carries one `v1` entry per active secret; the request is valid if any of them matches.
- The provider retries a delivery for up to 24 hours. An event whose id was already processed is acknowledged with 200 and not processed again.
- Logs for rejected requests never contain the secret.

## Out of scope
- Rotating the secret from the merchant dashboard.
- Storing raw webhook payloads for replay.

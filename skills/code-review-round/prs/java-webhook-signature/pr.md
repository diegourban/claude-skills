# Verify HMAC signatures on incoming payment webhooks

Language: java
Author: Lena

Right now `/webhooks/payments` trusts any POST that reaches it, so anyone who
finds the URL can mark a payment as captured. This adds `WebhookVerifier`, which
recomputes the HMAC-SHA256 of `<timestamp>.<body>` with our endpoint secret and
compares it to the `v1` value in the signature header, and wires it into
`WebhookHandler` so unsigned or mis-signed events get a 401.
Replay is covered too: the timestamp is part of the signed payload, so an
attacker cannot reuse an old signature. Tests cover valid, tampered and
wrong-secret cases.

## Context (interviewer only, not shown in the PR)

Receives payment status webhooks from an external provider, a few hundred per minute at peak. The provider signs each request and retries for 24 hours on any non-2xx response. The handler sits on a public endpoint behind the load balancer.

If asked: the provider rotates the signing secret a few times a year and sends both signatures for a day while it does. The payment processor is not idempotent; updating a status twice also sends the merchant a second notification.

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

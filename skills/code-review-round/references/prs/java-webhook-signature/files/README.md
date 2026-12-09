# Webhook signature verification

Every payment webhook carries an HMAC-SHA256 signature. Process the event only
when `WebhookVerifier.verify` returns true; `WebhookHandler` does this for you.

## Header

The sender puts the signature in the `X-Webhook-Signature` header:

    X-Webhook-Signature: t=1767225600,v1=5f1c...e9

`v1` is the lowercase hex HMAC-SHA256 of `<t>.<raw body>`, keyed with the
endpoint secret from the dashboard.

## Usage

```java
WebhookHandler handler = new WebhookHandler(new WebhookVerifier(secret), events::publish);
int status = handler.handle(request.header(WebhookVerifier.SIGNATURE_HEADER), rawBody);
```

Pass the raw request body exactly as received; re-serialised JSON will not match.

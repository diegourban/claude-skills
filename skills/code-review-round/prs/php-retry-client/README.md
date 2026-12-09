# Retrying payment provider client

`RetryingPaymentClient` wraps calls to the card payment provider and retries
failures with exponential backoff, so a brief provider outage does not fail
a customer's checkout.

## Usage

```php
$client = new RetryingPaymentClient(
    new CurlTransport(),
    $logger,
    'https://api.provider.example',
    $apiKey,
);

$charge = $client->request('POST', '/charges', [
    'amount' => 1000,
    'currency' => 'EUR',
    'source' => $cardToken,
]);
```

## Options

- `maxAttempts` (default 3): how many times a failed call is retried after the
  first attempt.
- `baseDelayMs` (default 200): delay before the first retry, doubled for each
  following retry up to 5 seconds.

Network errors and error responses are retried; the last failure is thrown
as a `RuntimeException`.

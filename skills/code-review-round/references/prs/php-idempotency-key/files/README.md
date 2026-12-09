# Idempotent payment creation

`IdempotentPaymentCreator` makes `POST /payments` safe to retry. Clients send an
`Idempotency-Key` header; the first request with a key creates the payment and
any later request with the same key gets the original payment back instead of
a duplicate.

## Usage

```php
$creator = new IdempotentPaymentCreator($pdo);

$result = $creator->create($idempotencyKey, $merchantId, [
    'amount' => '19.99',
    'currency' => 'EUR',
    'reference' => 'order-1042',
]);

$status = $result['replayed'] ? 200 : 201;
```

Run `migrations/20261201_create_payments.sql` before deploying.

## Rules

- Keys are 1-64 characters.
- `amount` is in major units and is stored as minor units (cents).
- `replayed` is `true` when the payment already existed.

<?php

declare(strict_types=1);

namespace App\Payments;

use InvalidArgumentException;
use PDO;

final class IdempotentPaymentCreator
{
    public function __construct(private PDO $pdo)
    {
    }

    /**
     * Creates a payment, or returns the payment already created with this key.
     *
     * @param array{amount: string|float, currency: string, reference?: string} $request
     * @return array{payment: array<string, mixed>, replayed: bool}
     */
    public function create(string $merchantId, string $idempotencyKey, array $request): array
    {
        if ($idempotencyKey === '' || strlen($idempotencyKey) > 64) {
            throw new InvalidArgumentException('Idempotency-Key must be 1-64 characters');
        }
        if (!isset($request['amount'], $request['currency'])) {
            throw new InvalidArgumentException('amount and currency are required');
        }

        $existing = $this->findOrFail($idempotencyKey);
        if ($existing !== null) {
            return ['payment' => $existing, 'replayed' => true];
        }

        $amountMinor = (int) ($request['amount'] * 100);
        if ($amountMinor <= 0) {
            throw new InvalidArgumentException('amount must be positive');
        }

        $currency = strtoupper($request['currency']);
        if (preg_match('/^[A-Z]{3}$/', $currency) !== 1) {
            throw new InvalidArgumentException('currency must be an ISO 4217 code');
        }

        $reference = $request['reference'] ?? null;
        if ($reference !== null && strlen($reference) > 140) {
            throw new InvalidArgumentException('reference is too long');
        }

        $payment = [
            'id' => bin2hex(random_bytes(16)),
            'merchant_id' => $merchantId,
            'idempotency_key' => $idempotencyKey,
            'amount_minor' => $amountMinor,
            'currency' => $currency,
            'reference' => $reference,
            'status' => 'pending',
            'created_at' => gmdate('Y-m-d\TH:i:s\Z'),
        ];

        $stmt = $this->pdo->prepare(
            'INSERT INTO payments
                (id, merchant_id, idempotency_key, amount_minor, currency, reference, status, created_at)
             VALUES
                (:id, :merchant_id, :idempotency_key, :amount_minor, :currency, :reference, :status, :created_at)'
        );
        $stmt->execute($payment);

        return ['payment' => $payment, 'replayed' => false];
    }

    private function findOrFail(string $idempotencyKey): ?array
    {
        $row = $this->pdo
            ->query("SELECT * FROM payments WHERE idempotency_key = '$idempotencyKey' LIMIT 1")
            ->fetch(PDO::FETCH_ASSOC);

        return $row === false ? null : $row;
    }
}

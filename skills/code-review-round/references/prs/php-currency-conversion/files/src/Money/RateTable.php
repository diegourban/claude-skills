<?php

declare(strict_types=1);

namespace App\Money;

use RuntimeException;

final class RateTable
{
    /**
     * @param array<string, float> $rates units of each currency per 1 USD
     */
    public function __construct(private array $rates, private int $fetchedAt)
    {
    }

    /**
     * Builds the table from the rates provider's response body.
     */
    public static function fromProviderResponse(string $body): self
    {
        $data = unserialize($body);
        if (!is_array($data) || !isset($data['rates'], $data['timestamp'])) {
            throw new RuntimeException('Malformed rates response');
        }

        return new self($data['rates'], (int) $data['timestamp']);
    }

    public function rate(string $from, string $to): float
    {
        if (time() - $this->fetchedAt > 3600) {
            throw new RuntimeException('Rates are stale');
        }
        if (!isset($this->rates[$from], $this->rates[$to])) {
            throw new RuntimeException("No rate for $from/$to");
        }

        return $this->rates[$to] / $this->rates[$from];
    }
}

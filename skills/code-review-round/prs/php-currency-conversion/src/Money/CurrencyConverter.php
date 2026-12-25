<?php

declare(strict_types=1);

namespace App\Money;

use InvalidArgumentException;

final class CurrencyConverter
{
    public const SUPPORTED = ['USD', 'EUR', 'GBP', 'JPY', 'KWD'];

    public function __construct(private RateTable $rates)
    {
    }

    public function convert(float $amount, string $from, string $to): float
    {
        $f = strtoupper($from);
        $t = strtoupper($to);
        foreach ([$f, $t] as $c) {
            if (!array_search($c, self::SUPPORTED, true)) {
                throw new InvalidArgumentException("Unsupported currency $c");
            }
        }
        if ($f === $t) {
            return $amount;
        }

        $r = $this->rates->rate($f, $t);

        return round($amount * $r, 2);
    }
}

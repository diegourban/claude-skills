<?php

declare(strict_types=1);

namespace App\Money;

final class AmountFormatter
{
    private const SYMBOLS = [
        'USD' => '$',
        'EUR' => '€',
        'GBP' => '£',
        'JPY' => '¥',
        'KWD' => 'KD ',
    ];

    public function format(float $amount, string $currency): string
    {
        $currency = strtoupper($currency);
        $symbol = self::SYMBOLS[$currency] ?? $currency . ' ';
        $sign = $amount < 0 ? '-' : '';

        return $sign . $symbol . number_format(abs($amount), 2, '.', ',');
    }
}

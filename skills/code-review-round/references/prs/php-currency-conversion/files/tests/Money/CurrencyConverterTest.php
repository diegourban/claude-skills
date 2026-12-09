<?php

declare(strict_types=1);

namespace App\Tests\Money;

use App\Money\AmountFormatter;
use App\Money\CurrencyConverter;
use App\Money\RateTable;
use PHPUnit\Framework\TestCase;

final class CurrencyConverterTest extends TestCase
{
    private CurrencyConverter $converter;

    protected function setUp(): void
    {
        $rates = new RateTable(['USD' => 1.0, 'EUR' => 0.92, 'GBP' => 0.79, 'JPY' => 151.4], time());
        $this->converter = new CurrencyConverter($rates);
    }

    public function testConvertsEurToGbp(): void
    {
        $this->assertSame(85.87, $this->converter->convert(100.0, 'EUR', 'GBP'));
    }

    public function testSameCurrencyIsUnchanged(): void
    {
        $this->assertSame(42.5, $this->converter->convert(42.5, 'gbp', 'GBP'));
    }

    public function testFormatsAmount(): void
    {
        $formatted = (new AmountFormatter())->format(1234.5, 'EUR');

        $this->assertIsString($formatted);
    }
}

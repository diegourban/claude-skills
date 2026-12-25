# Currency conversion

Converts payment amounts between the currencies we settle in and formats them
for receipts and the merchant dashboard.

## Usage

```php
$rates = RateTable::fromProviderResponse($httpResponse->getBody());
$converter = new CurrencyConverter($rates);

$gbp = $converter->convert(100.0, 'EUR', 'GBP');      // 85.87
echo (new AmountFormatter())->format($gbp, 'GBP');    // £85.87
```

Supported currencies: USD, EUR, GBP, JPY, KWD.

## Notes

- Rates are quoted per 1 USD and cross rates are derived from them.
- Rates older than one hour are rejected.
- Results are rounded with banker's rounding (half to even) so that
  rounding errors cancel out across many conversions.

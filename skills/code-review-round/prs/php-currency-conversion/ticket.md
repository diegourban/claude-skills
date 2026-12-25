# RPT-118: Show settlement amounts in the merchant's reporting currency

## Story
As a merchant, I want my settlement reports and receipts shown in my
reporting currency, so that I can match payouts to my books without
converting them by hand.

## Acceptance criteria
- Supported reporting currencies are USD, EUR, GBP, SEK, JPY and KWD.
- Conversion uses the latest rates from the rates provider; rates older than one hour are refused with an error.
- Converting an amount to its own currency returns it unchanged.
- An unsupported currency fails with an error that names it.
- Receipts show the ISO 4217 code before the amount, e.g. `EUR 1,234.50`, never a symbol, because `$` and `¥` are ambiguous across currencies.

## Out of scope
- Historical rates for past settlements.
- Letting merchants choose a rate source.

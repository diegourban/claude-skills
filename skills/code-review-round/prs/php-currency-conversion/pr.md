# Add currency conversion and amount formatting for settlements

Language: php
Author: Tomasz

Merchants can now see payouts in their own currency. This adds a `RateTable`
built from the rates provider's response, a `CurrencyConverter` that derives
cross rates from USD-based quotes, and an `AmountFormatter` for receipts.
Rates older than an hour are rejected so we never convert on stale data.
Amounts stay as floats; because we round to two decimals on the way out,
precision errors never accumulate and the output is correct for every
supported currency, including JPY and KWD.

## Context (interviewer only, not shown in the PR)

Used by the settlement reports to show amounts in the merchant's reporting currency. Rates come from a provider endpoint refreshed every few minutes. Merchants operate in EUR, GBP, SEK, JPY and a few others.

If asked: the ticket's currency list is the reporting team's, agreed with finance. Receipts go to merchants in several countries, so finance wants an unambiguous currency on every amount.

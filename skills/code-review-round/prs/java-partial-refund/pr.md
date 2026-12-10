# Support partial refunds against a captured payment

Language: java
Author: Tomasz

Merchants keep asking support to refund part of an order (one item out of three,
a late-delivery discount), and today we can only refund the full payment.
This adds `RefundCalculator`, which validates a requested refund against the
payment and works out the pro-rata share of our processing fee to hand back,
and `RefundService`, which tracks how much has been refunded per payment.
All money is `BigDecimal` end to end, so there is no floating-point drift
in the fee share. Refunds close 90 days after capture, matching the card
scheme rules. Unit tests cover the calculator.

## Context (interviewer only, not shown in the PR)

Called by the merchant dashboard and the public refunds API, a few thousand refunds a day. A payment can be refunded in several parts over weeks. Refunds above the remaining amount must be rejected; failures should leave the payment untouched.

If asked: the ticket is the agreed spec, and product confirmed it after checking the card scheme rules; the PR description's wording is the author's. Amounts are in the payment's currency, which has two decimal places.

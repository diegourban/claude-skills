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

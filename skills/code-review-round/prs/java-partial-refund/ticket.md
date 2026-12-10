# PAY-412: Partial refunds on captured payments

## Story
As a merchant, I want to refund part of a captured payment, in one or more
steps, so that I can compensate a customer for a single item or a late
delivery without refunding the whole order.

## Acceptance criteria
- A merchant can refund their own captured payments, in as many partial refunds as they need.
- The total refunded on a payment never exceeds the captured amount.
- Refunds are accepted up to 180 days after capture; later requests fail with "Refund window has closed".
- A refund amount must be positive and have at most two decimal places; anything else is rejected before the refunded total changes.
- Our processing fee is returned pro rata to the refunded share, rounded to the cent.
- A rejected refund leaves the payment's refunded total unchanged.

## Out of scope
- Refunding to a card other than the one charged.
- Cancelling or reversing a refund once issued.

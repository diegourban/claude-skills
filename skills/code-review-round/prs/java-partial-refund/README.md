# Partial refunds

Refund part of a captured payment, as many times as needed, up to the
original amount.

## Usage

```java
RefundService refunds = new RefundService(paymentsById);
RefundCalculator.RefundQuote quote = refunds.refund("pay_123", new BigDecimal("25.00"));
```

`refund` checks the requested amount against what is still refundable on the
payment (the original amount minus earlier refunds) and returns the refunded
amount plus the share of the processing fee handed back to the merchant.

## Rules

- Refunds are accepted up to 90 days after capture.
- The fee share is pro rata to the refunded amount, to the cent.

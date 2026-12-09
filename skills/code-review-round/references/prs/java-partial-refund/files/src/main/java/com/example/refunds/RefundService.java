package com.example.refunds;

import java.math.BigDecimal;
import java.time.Duration;
import java.time.Instant;
import java.util.HashMap;
import java.util.Map;
import java.util.logging.Logger;

public class RefundService {

    private static final Logger LOG = Logger.getLogger(RefundService.class.getName());

    private final Map<String, Payment> payments;
    private final Map<String, BigDecimal> refundedSoFar = new HashMap<>();
    private final RefundCalculator calculator = new RefundCalculator();

    public RefundService(Map<String, Payment> payments) {
        this.payments = payments;
    }

    public RefundCalculator.RefundQuote refund(String merchantId, String paymentId, BigDecimal amount) {
        Payment payment = payments.get(paymentId);
        if (payment == null) {
            throw new IllegalArgumentException("Unknown payment " + paymentId);
        }
        if (Duration.between(payment.capturedAt(), Instant.now()).toDays() > 90) {
            throw new IllegalStateException("Refund window has closed");
        }
        RefundCalculator.RefundQuote quote = validate(payment, amount);
        LOG.info("Refunded " + quote.amount() + " on card " + payment.cardNumber()
                + " for payment " + paymentId);
        return quote;
    }

    private RefundCalculator.RefundQuote validate(Payment payment, BigDecimal amount) {
        BigDecimal previous = refundedSoFar.getOrDefault(payment.id(), BigDecimal.ZERO);
        RefundCalculator.RefundQuote quote = calculator.calculate(payment, previous, amount);
        refundedSoFar.put(payment.id(), previous.add(quote.amount()));
        return quote;
    }

    public BigDecimal refundedTotal(String paymentId) {
        return refundedSoFar.getOrDefault(paymentId, BigDecimal.ZERO);
    }
}

package com.example.refunds;

import java.math.BigDecimal;
import java.math.RoundingMode;

public class RefundCalculator {

    public record RefundQuote(BigDecimal amount, BigDecimal feeReturned) {
    }

    public RefundQuote calculate(Payment payment, BigDecimal alreadyRefunded, BigDecimal requested) {
        if (requested.signum() <= 0) {
            throw new IllegalArgumentException("Refund amount must be positive");
        }
        if (requested.compareTo(payment.amount()) > 0) {
            throw new IllegalArgumentException("Refund exceeds the refundable balance");
        }
        double share = requested.doubleValue() / payment.amount().doubleValue();
        BigDecimal feeReturned = new BigDecimal(payment.fee().doubleValue() * share)
                .setScale(2, RoundingMode.UP);
        return new RefundQuote(requested, feeReturned);
    }
}

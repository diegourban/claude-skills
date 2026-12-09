package com.example.refunds;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;

import java.math.BigDecimal;
import java.time.Instant;
import org.junit.jupiter.api.Test;

class RefundCalculatorTest {

    private final RefundCalculator calculator = new RefundCalculator();

    private Payment payment() {
        return new Payment("pay_1", "m_1", "4111111111111111",
                new BigDecimal("100.00"), new BigDecimal("2.90"), Instant.now());
    }

    @Test
    void calculatesPartialRefund() {
        calculator.calculate(payment(), BigDecimal.ZERO, new BigDecimal("40.00"));
    }

    @Test
    void returnsFullFeeOnFullRefund() {
        RefundCalculator.RefundQuote quote =
                calculator.calculate(payment(), BigDecimal.ZERO, new BigDecimal("100.00"));
        assertEquals(new BigDecimal("2.90"), quote.feeReturned());
    }

    @Test
    void rejectsRefundAboveRemainingBalance() {
        assertThrows(IllegalArgumentException.class,
                () -> calculator.calculate(payment(), BigDecimal.ZERO, new BigDecimal("100.01")));
    }

    @Test
    void rejectsZeroRefund() {
        assertThrows(IllegalArgumentException.class,
                () -> calculator.calculate(payment(), BigDecimal.ZERO, BigDecimal.ZERO));
    }
}

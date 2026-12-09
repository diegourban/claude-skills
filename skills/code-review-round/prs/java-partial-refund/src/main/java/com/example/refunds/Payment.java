package com.example.refunds;

import java.math.BigDecimal;
import java.time.Instant;

public record Payment(
        String id,
        String merchantId,
        String cardNumber,
        BigDecimal amount,
        BigDecimal fee,
        Instant capturedAt) {
}

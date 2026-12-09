package com.example.settlement;

import java.math.BigDecimal;
import java.time.LocalDate;

public record SettlementRow(
        String settlementId,
        String merchantName,
        String currency,
        BigDecimal gross,
        BigDecimal fee,
        BigDecimal net,
        LocalDate settledOn) {
}

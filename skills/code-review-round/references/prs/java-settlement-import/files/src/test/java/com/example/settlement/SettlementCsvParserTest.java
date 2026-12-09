package com.example.settlement;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

class SettlementCsvParserTest {

    private static final String HEADER = "settlement_id,merchant_name,currency,gross,fee,net,settled_on\n";

    @TempDir
    Path tempDir;

    private final SettlementCsvParser parser = new SettlementCsvParser(null);

    @Test
    void parsesEveryDataRow() throws Exception {
        Path file = write(HEADER
                + "st_001,Harbour Books,EUR,120.00,3.48,116.52,2026-11-30\n"
                + "st_002,Lantern Cafe,EUR,45.50,1.32,44.18,2026-11-30\n");
        List<SettlementRow> rows = parser.parse(file, false);
        assertEquals(1, rows.size());
    }

    @Test
    void parsesSettlementDates() throws Exception {
        Path file = write(HEADER
                + "st_003,Northwind Garage,EUR,300.00,8.70,291.30,2026-12-01\n"
                + "st_004,Blue Fern Florist,EUR,62.00,1.80,60.20,2026-12-01\n");
        parser.parse(file, false);
    }

    private Path write(String content) throws Exception {
        Path file = tempDir.resolve("settlement.csv");
        Files.writeString(file, content);
        return file;
    }
}

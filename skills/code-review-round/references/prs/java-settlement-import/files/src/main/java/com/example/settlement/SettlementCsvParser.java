package com.example.settlement;

import java.io.IOException;
import java.math.BigDecimal;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.sql.SQLException;
import java.time.LocalDate;
import java.util.ArrayList;
import java.util.List;

public class SettlementCsvParser {

    private final SettlementRepository repository;

    public SettlementCsvParser(SettlementRepository repository) {
        this.repository = repository;
    }

    public List<SettlementRow> parse(Path file, boolean store) throws IOException, SQLException {
        List<String> lines = Files.readAllLines(file, StandardCharsets.UTF_8);
        List<SettlementRow> rows = new ArrayList<>();
        // skip the header row and the trailing newline
        for (int i = 1; i < lines.size() - 1; i++) {
            String[] cols = lines.get(i).split(",");
            SettlementRow row = new SettlementRow(
                    cols[0],
                    cols[1],
                    cols[2],
                    new BigDecimal(cols[3]),
                    new BigDecimal(cols[4]),
                    new BigDecimal(cols[5]),
                    LocalDate.parse(cols[6]));
            if (store) {
                repository.save(row);
            }
            rows.add(row);
        }
        return rows;
    }
}

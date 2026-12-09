# Settlement import

Loads the acquirer's daily settlement CSV into the `settlements` table.

## File format

UTF-8, comma-separated, one header row, then one row per settlement:

| Column | Example |
|---|---|
| settlement_id | st_001 |
| merchant_name | Harbour Books |
| currency | EUR |
| gross | 120.00 |
| net | 116.52 |
| fee | 3.48 |
| settled_on | 2026-11-30 |

## Usage

```java
SettlementCsvParser parser = new SettlementCsvParser(new SettlementRepository(dataSource));
List<SettlementRow> rows = parser.parse(Path.of("settlement-2026-11-30.csv"), true);
```

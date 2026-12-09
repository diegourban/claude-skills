# Import daily settlement CSV into the settlements table

Language: java
Author: Rafael

Our acquirer drops a settlement CSV every morning and finance reconciles it by
hand in a spreadsheet. This adds `SettlementCsvParser`, which reads the file
into `SettlementRow`s and, when `store` is true, writes each row to the
`settlements` table through `SettlementRepository` (plain JDBC, no new
dependencies). There is no try-with-resources in the repository because the
statement is closed automatically when the connection goes back to the pool.
Amounts are parsed straight into `BigDecimal`. A test covers a two-row file.

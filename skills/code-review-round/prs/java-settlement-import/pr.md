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

## Context (interviewer only, not shown in the PR)

A nightly job imports the acquirer's settlement file, 20,000 to 60,000 rows, into the settlements table that finance reconciles each morning. The file arrives over SFTP; the job can be re-run by an operator if it fails.

If asked: the acquirer's file format is the one described in the ticket; the sample the author tested with was hand-made. Finance treats any row where the amounts do not add up as a break they must see.

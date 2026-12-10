# FIN-231: Import the acquirer's daily settlement file

## Story
As a finance analyst, I want the acquirer's daily settlement CSV loaded into
the `settlements` table every night, so that reconciliation starts from the
database instead of a hand-built spreadsheet.

## Acceptance criteria
- The nightly job reads the file from the SFTP drop and loads every data row into `settlements`.
- Columns are `settlement_id, merchant_name, currency, gross, fee, net, settled_on`; the header row is skipped.
- The acquirer sends `settled_on` as `DD/MM/YYYY` (e.g. `30/11/2026`); it is stored as a date.
- Amounts are stored exactly as they appear in the file, with no floating-point conversion.
- A row where `gross - fee` does not equal `net` is not loaded; it is reported as a reconciliation break with its settlement id and line number.
- An operator can re-run the job for the same file after a failure.

## Out of scope
- Matching settlements against our own transaction records (FIN-232).
- Alerting finance when the file is late.

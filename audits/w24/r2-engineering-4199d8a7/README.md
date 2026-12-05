# Revision 2 engineering controls for Goose constants and Rust 128-bit integers

Both revised cards produced all four required outcomes on the deployed worker and private referee. Each reference passed, the wrong submission produced a witnessed mismatch, and the missing and duplicate controls held with the expected reason. All eight receipts have distinct nonces. The recorded and planned counts agree at 16 cases per Goose control and 31 per Rust control. The [verified ledger](verified-controls.tsv) has SHA-256 `df33dead12afe1cc4f1164bcb0694178e041cbbbea97f9f3041d8c83e16edfeb`.

The admission field preserves the status when the engineering receipts were sealed. Stella's [independent reviews](../independent-reviews/verdicts.tsv) subsequently recorded FIX on both revisions. The Goose driver needs caller-buffer checks and the Rust card needs a test of its Go hook. The deployment evidence applies to the specific reviewed behavior exercised. Revision 1 receipts remain historical.

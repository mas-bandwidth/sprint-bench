# W24 control results

The table covers the 96-card W24 panel `2c9d3b1d445407ba3a1bdff41c8d3ea334031964ec9733117773d68d27cac178`. Each card has five end-to-end control entries. An unverified entry has no completed receipt in this snapshot. Supplemental rows exercise the native parent response comparator with ordinary output fixtures. Those rows cover the result protocol only.

136 of 480 requested end-to-end receipts are present. The deployed reference checks return red for a successful process that emits zero or two ordinary JSON replies. The promotion rule requires a hold for either outcome. This was reproduced end to end on the Python ranged-integer card. Independent parent-boundary checks reproduce both outcomes across all 96 cards. Every parent-boundary wrong-value fixture produced a witnessed mismatch.

| End-to-end control | Observed outcomes |
|---|---|
| reference | 34 green, 2 red |
| wrong | 11 mismatch |
| missing | 1 red |
| duplicate | 1 red |
| BASE | 12 mismatch, 75 red |

A reference passes only when both public and hidden checks pass. Diagnostic evidence remains in the private receipts. Base red alone establishes neither a wrong-value witness nor fairness.

# W24 control results

The table covers the 96-card W24 panel `2c9d3b1d445407ba3a1bdff41c8d3ea334031964ec9733117773d68d27cac178`. Each card has five end-to-end control entries. An unverified entry has no completed receipt in this snapshot. Supplemental rows exercise the native parent response comparator with ordinary output fixtures. Those rows cover the result protocol only.

403 of 480 requested end-to-end receipts are present. The deployed reference checks return red for a successful process that emits zero or two ordinary JSON replies. The promotion rule requires a hold for either outcome. This was reproduced end to end on the Python ranged-integer card. Independent parent-boundary checks reproduce both outcomes across all 96 cards. Every parent-boundary wrong-value fixture produced a witnessed mismatch.

| End-to-end control | Observed outcomes |
|---|---|
| reference | 46 green, 27 red |
| wrong | 64 mismatch, 16 red |
| missing | 77 red |
| duplicate | 77 red |
| BASE | 12 mismatch, 84 red |

| Positive control source | Public gate | Hidden grader | Cards |
|---|---|---|---:|
| Independently solved by Terra | green | green | 25 |
| Referee author runtime witness | red | green | 27 |
| Retained W24 solver submission | green | green | 21 |

Zero cards have a manifest-authenticated canonical reference pass. Passing independent solver submissions establish a positive end-to-end replay under the deployed grader. A referee author’s pinned runtime witness establishes the behavior of that adapter input and can still leave the public gate red. Such witnesses and solver submissions are each labeled separately; neither is counted as a manifest-authenticated canonical reference. A positive control passes only when both public and hidden checks pass. Diagnostic evidence remains in the private receipts. A fixture that fails before it can emit a reply leaves its output-control expectation unverified. Base red alone establishes neither a wrong-value witness nor fairness.

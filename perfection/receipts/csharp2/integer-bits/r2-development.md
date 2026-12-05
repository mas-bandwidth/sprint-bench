# C# integer bits revision 2 development proof

The isolated Linux run used Go 1.26.10 and .NET SDK 10.0.403. The trusted driver collects the exact status from Encode and Decode. On success it collects the bit count and either the decoded field values or the encoded byte count and bytes. Widths and field counts vary between cases.

| Control | Public gate | Private referee | Witness |
|---|---|---|---|
| Unmodified BASE | Red | Build exited 1 | Both named public tests reported unimplemented. Zero private cases ran. |
| Retained DeepSeek Flash solution | Green | Green | 25 of 25 comparisons completed. |
| Compiling mutant | Red | Red | Two named completed mismatches, case-0014 and case-0020. |

BASE: `96c68a4acdcec005f7b28826bc32ddd54cafb4eb`. Public code: `73926c7103224759b5d8138b96fd9d538f493429`. Private fixture digest: `8cafff8c519a9cf69f859dd3800521d6186598e9de40e49d59cc79957552535f`. Panel with the private fixture installed: `ec59da7f3d8a2222d9ff15b69527e9a005976a87adf8fc292c86a5725ee07522`. The published draft panel uses the public fixture.

All three controls ran through run.sh --diagnose. The BASE build result supplies no completed private mismatch. This receipt covers the revision-2 development scorer on Linux. Final deployed-panel reproof and independent review remain open.

The repair adds no required solver API or dependency. The same four files and offline toolchain implement the public contract. A retained Flash solution passed the revised suite, without modifications. It was originally written for the prior brief; its replay does not establish a fresh solve from revision 2.

Private log SHA-256s:

- BASE: `2845895330b64e91f185818e9f9c3e21ddfdf1d84c2b967649db901de5e28239`
- Retained solution: `3229ebf4911aa5f64ec9ed87c654546ecbb6a8e943ca9f9329a0cb03eb14039b`
- Mutant: `12ee0d4de6e4d7b8a456d0858abc39d4206895fbfccffd98b4a71f89534070f0`

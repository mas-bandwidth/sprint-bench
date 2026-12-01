# Zig and Odin p06 qualification

From the private referee checkout, run `python3 controls/native06/check.py zig /path/to/zig-base` or use `odin` and its base. The runner copies the public root into a temporary directory and stages four candidates there. The dispatcher builds each native slot in the candidate wall. Each observation gets a fresh writable directory and a read-only executable.

The public bridge passes the operation, layout, maximum and input hex to the native handler. Zig receives the four fields in the P06_OP, P06_LAYOUT, P06_MAX and P06_HEX environment variables; Odin reads the same four command-line arguments. The handler returns a refusal class or its measured bit length and actual bytes. The bridge renders the protocol JSON, including decoded text for accepted string reads. Only the outer comparator receives expected answers.

This pilot covers the string(8) and bytes(8) layouts of the pinned p06 ledger. Public examples for the lookup control come only from the public packet-write-text fixture. The compiled silent control returns successfully and emits nothing.

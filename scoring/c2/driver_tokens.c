/* Compiled as C11 or C++20. The slot owns the reply until we copy it to stdout.
   As C11 the slot header sees what every generated c2 unit header gives it:
   <stdint.h> and the foundation c2_runtime.h are included before it. */
#include <stddef.h>
#include <stdio.h>
#include <stdlib.h>
#ifndef __cplusplus
#include <stdint.h>
#include "c2_runtime.h"
#endif
#include SLOT_HEADER

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    const char **tokens = (const char **)calloc((size_t)argc, sizeof(*tokens));
    if (!tokens) return 1;
    for (int i = 1; i < argc; ++i) tokens[i - 1] = argv[i];

    size_t length = 0;
    const char *reply = SLOT_RUN(argc - 1, tokens, &length);
    if (!reply || !length) return 1;
    for (size_t i = 0; i < length; ++i) {
        const unsigned char ch = (unsigned char)reply[i];
        if (ch < 32 || ch > 126) return 1;
    }
    const int ok = fwrite(reply, 1, length, stdout) == length && putchar('\n') != EOF;
    free(tokens);
    return ok ? 0 : 1;
}

// Build this program inside the candidate module so the external caller imports
// precisely the Goose runtime assembled by the pinned schema package.
package main

import (
    "os"

    "github.com/mas-bandwidth/schema/v3/internal/codegen/goose2"
)

func main() {
    if err := os.WriteFile("goose2.goose", []byte(goose2.Runtime()), 0600); err != nil {
        panic(err)
    }
}

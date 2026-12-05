// The parent foundation, including its embedded slot files, comes from the pinned checkout.
package main

import (
    "fmt"
    "os"
    "path/filepath"
    "strings"

    "github.com/mas-bandwidth/schema/v3/internal/codegen/csharp2"
    "github.com/mas-bandwidth/schema/v3/ir"
)

func emit(dir string) error {
    files, err := csharp2.Generate(&ir.Unit{Package: "trial"})
    if err != nil { return err }
    for _, required := range []string{"Schema.cs", "slot_p02-int-bits.cs"} {
        if _, ok := files[required]; !ok { return fmt.Errorf("Generate omitted %s", required) }
    }
    for name, contents := range files {
        if filepath.Base(name) != name || !strings.HasSuffix(name, ".cs") {
            return fmt.Errorf("unexpected C# source path %q", name)
        }
        if err := os.WriteFile(filepath.Join(dir, name), contents, 0600); err != nil { return err }
    }
    return nil
}

func main() {
    if err := emit(os.Args[1]); err != nil { fmt.Fprintln(os.Stderr, err); os.Exit(1) }
}

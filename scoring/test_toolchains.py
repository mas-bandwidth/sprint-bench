"""Tests for the infrastructure signatures. Run: python3 -m unittest discover scoring."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import run_card
import toolchains

DW = 'go test -tags schema_leg_csharp2 -v -count=1 -run "^TestSlot_Csharp2_P01ConstEnumFlags(|NegativeControl)$" ./internal/codegen/csharp2/'
A, B = "TestSlot_Csharp2_P01ConstEnumFlags", "TestSlot_Csharp2_P01ConstEnumFlagsNegativeControl"
WORKLOADS = 'An issue was encountered verifying workloads. For more information, run "dotnet workload update".'

# The gate output of a csharp2 card whose dotnet build stalled in the wall (no passwd entry):
# the card's own test killed the build at its limit and reported both tests as FAIL.
STALLED_GATE = f"""=== RUN   {A}
=== RUN   {B}
    slot_p01-const-enum-flags_test.go:140: dotnet [build Prog.csproj -v q] failed: signal: killed
        output:
        {WORKLOADS}
--- FAIL: {B} (60.08s)
    slot_p01-const-enum-flags_test.go:101: dotnet [build Prog.csproj -v q] failed: signal: killed
        output:
        {WORKLOADS}
--- FAIL: {A} (60.08s)
FAIL
FAIL\tgithub.com/mas-bandwidth/schema/v3/internal/codegen/csharp2\t60.084s
FAIL
"""


class InfraSignatureTest(unittest.TestCase):
    def test_dotnet_workload_message_is_infrastructure(self):
        self.assertEqual(toolchains.infra_signature(WORKLOADS), "An issue was encountered verifying workloads")

    def test_a_stalled_dotnet_gate_holds_and_is_never_a_fail(self):
        verdict, cause = run_card.judge_gate(DW, 1, STALLED_GATE)
        self.assertEqual(verdict, "hold")
        self.assertIn("verifying workloads", cause)

    def test_an_ordinary_csharp_failure_is_still_red(self):
        text = f"""    slot_test.go:101: app failed: exit status 1\n--- FAIL: {A} (1.0s)\n--- PASS: {B} (1.0s)\nFAIL\n"""
        self.assertEqual(run_card.judge_gate(DW, 1, text)[0], "fail")

    def test_a_missing_dotnet_runtime_holds(self):
        text = (f"    slot_test.go:66: /tmp/x/bin/Debug/net10.0/app [] failed: exit status 131\n        output:\n"
                f"        You must install .NET to run this application.\n--- FAIL: {A} (2.3s)\n--- FAIL: {B} (2.3s)\nFAIL\n")
        self.assertEqual(run_card.judge_gate(DW, 1, text)[0], "hold")

    def test_clean_output_has_no_signature(self):
        self.assertEqual(toolchains.infra_signature(f"--- PASS: {A} (1.0s)\nok\n"), "")


if __name__ == "__main__":
    unittest.main()

"""Pure tests for keyproxy.py: prices, the stop rule, arm labels, stream usage. No sockets, no network, no real time."""
import unittest
import keyproxy as kp


class KeyProxyTest(unittest.TestCase):
    def test_flash_prices(self):
        listed, upper = kp.cost(1_000_000, 500_000, 1_000_000, model="deepseek-flash")
        self.assertAlmostEqual(listed, 0.15 + 0.003 + 1.20)
        self.assertAlmostEqual(upper, 0.30 + 1.20)

    def test_pro_prices(self):
        listed, upper = kp.cost(1_000_000, 0, 1_000_000, model="deepseek-v4-pro")
        self.assertAlmostEqual(listed, 1.32 + 3.96)
        self.assertAlmostEqual(upper, listed)

    def test_unknown_model_is_priced_at_the_dearest(self):
        self.assertEqual(kp.cost(10, 0, 10, model="other"), kp.cost(10, 0, 10, model="deepseek-v4-pro"))

    def test_stop_rule(self):
        self.assertTrue(kp.may_start(41.0, 0.5, 0.25, 45.0, 3.0))
        self.assertFalse(kp.may_start(41.0, 0.5, 1.60, 45.0, 3.0))
        self.assertFalse(kp.may_start(42.01, 0.0, 0.0, 45.0, 3.0))

    def test_arm_of(self):
        self.assertEqual(kp.arm_of("agent-dsflash/c2_c01-x"), "agent-dsflash")
        self.assertEqual(kp.arm_of("stock-dsflash"), "stock-dsflash")
        self.assertEqual(kp.arm_of(""), "-")

    def test_stream_usage_takes_the_last(self):
        lines = [b'data: {"usage": {"prompt_tokens": 5, "completion_tokens": 1}}\n',
                 b'data: {"usage": {"prompt_tokens": 9, "prompt_cache_hit_tokens": 4, "completion_tokens": 3}}\n',
                 b"data: [DONE]\n"]
        self.assertEqual(kp.stream_usage(lines), (9, 4, 3))


if __name__ == "__main__":
    unittest.main()

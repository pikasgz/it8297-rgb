import importlib.util
import pathlib
import sys
import types
import unittest

sys.modules.setdefault("hid", types.ModuleType("hid"))
MODULE_PATH = pathlib.Path(__file__).resolve().parents[1] / "it8297-rgb.py"
SPEC = importlib.util.spec_from_file_location("it8297_rgb", MODULE_PATH)
rgb = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(rgb)


class NativeModeTests(unittest.TestCase):
    def test_color_without_mode_defaults_to_fixed(self):
        self.assertEqual(rgb.resolve_mode_and_color("blue", None), ("fixed", "blue"))
        self.assertEqual(rgb.resolve_mode_and_color("#FF8000", None), ("fixed", "#FF8000"))
        self.assertEqual(rgb.resolve_mode_and_color("FF8000", None), ("fixed", "FF8000"))

    def test_explicit_fixed_mode_remains_supported(self):
        self.assertEqual(rgb.resolve_mode_and_color("fixed", "FF8000"), ("fixed", "FF8000"))

    def test_implicit_fixed_rejects_a_second_color_argument(self):
        with self.assertRaises(ValueError):
            rgb.resolve_mode_and_color("blue", "red")

    def test_only_six_documented_modes_are_exposed(self):
        self.assertEqual(
            set(rgb.MODES),
            {"off", "fixed", "pulse", "flash", "double-flash", "color-cycle"},
        )

    def test_fixed_mode_report_contains_bgr_and_brightness(self):
        report = rgb.build_report(rgb.CHANNELS[0], "fixed", (0x12, 0x34, 0x56), 100, "normal")
        self.assertEqual(len(report), 33)
        self.assertEqual(report[11], 0x01)
        self.assertEqual(report[12], 90)
        self.assertEqual(report[14:17], bytes((0x56, 0x34, 0x12)))

    def test_pulse_mode_is_native(self):
        report = rgb.build_report(rgb.CHANNELS[0], "pulse", (1, 2, 3), 80, "normal")
        self.assertEqual(report[11], 0x02)
        self.assertEqual(report[12], 80)
        self.assertEqual(report[31], 1)

    def test_flash_and_double_flash_share_mode_but_have_distinct_counts(self):
        flash = rgb.build_report(rgb.CHANNELS[0], "flash", (1, 2, 3), 100, "normal")
        double = rgb.build_report(rgb.CHANNELS[0], "double-flash", (1, 2, 3), 100, "normal")
        self.assertEqual(flash[11], 0x03)
        self.assertEqual(double[11], 0x03)
        self.assertEqual(flash[32], 1)
        self.assertEqual(double[32], 2)

    def test_color_cycle_is_native_and_has_no_fixed_color(self):
        report = rgb.build_report(rgb.CHANNELS[0], "color-cycle", (0, 0, 0), 100, "normal")
        self.assertEqual(report[11], 0x04)
        self.assertEqual(report[12], 100)
        self.assertEqual(report[14:17], b"\x00\x00\x00")
        self.assertEqual(report[30], 7)

    def test_apply_settings_sends_eight_channels_and_execute_command(self):
        class FakeDevice:
            def __init__(self):
                self.reports = []

            def send_feature_report(self, report):
                self.reports.append(report)
                return len(report)

        device = FakeDevice()
        rgb.apply_settings(device, "fixed", "FF0000", 90, "normal")
        self.assertEqual(len(device.reports), 9)
        self.assertEqual([report[1:3] for report in device.reports[:8]],
                         [bytes(channel) for channel in rgb.CHANNELS])
        self.assertEqual(device.reports[-1][:3], bytes((rgb.REPORT_ID, 0x28, 0xFF)))


if __name__ == "__main__":
    unittest.main()

"""Automated unit & security tests for Aero Fan Control."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import tempfile
import unittest
from pathlib import Path

from aero import DEVELOPER_PAYPAL_EMAIL, build_paypal_donate_url
from aero.config import CURVE_PRESETS, AeroConfig
from aero.curve import CurveController, evaluate_curve
from aero.hardware import DemoHardwareBackend, LinuxHardwareBackend
from aero.i18n import STRINGS, tr

HELPER_PATH = Path(__file__).resolve().parent.parent / "scripts" / "aero-helper"


def _load_helper_module():
    loader = importlib.machinery.SourceFileLoader("aero_helper", str(HELPER_PATH))
    spec = importlib.util.spec_from_loader("aero_helper", loader)
    assert spec is not None
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


class TestCurveLogic(unittest.TestCase):
    def test_evaluate_curve_interpolation_and_clamping(self) -> None:
        pts = [(40.0, 20.0), (60.0, 60.0), (80.0, 100.0)]
        self.assertAlmostEqual(evaluate_curve(pts, 25.0), 20.0)
        self.assertAlmostEqual(evaluate_curve(pts, 50.0), 40.0)
        self.assertAlmostEqual(evaluate_curve(pts, 70.0), 80.0)
        self.assertAlmostEqual(evaluate_curve(pts, 95.0), 100.0)

    def test_hysteresis_and_emergency_override(self) -> None:
        pts = [(40.0, 20.0), (60.0, 60.0), (80.0, 100.0)]
        ctrl = CurveController(hysteresis_c=4.0, emergency_temp_c=88.0, max_step_up=50.0, max_step_down=50.0)

        # Initial point at 60°C -> 60%
        self.assertAlmostEqual(ctrl.step(pts, 60.0), 60.0)
        # Drop by 2°C (within 4°C hysteresis) -> holds 60%
        self.assertAlmostEqual(ctrl.step(pts, 58.0), 60.0)
        # Drop by 5°C (past hysteresis) -> ramps down to 50%
        self.assertAlmostEqual(ctrl.step(pts, 55.0), 50.0)
        # Emergency temp >= 88°C -> immediately 100%
        self.assertAlmostEqual(ctrl.step(pts, 89.0), 100.0)
        self.assertTrue(ctrl.emergency_active)
        # Still in emergency until <= 84°C
        self.assertAlmostEqual(ctrl.step(pts, 86.0), 100.0)
        self.assertTrue(ctrl.emergency_active)
        # Drops below 84°C -> exits emergency
        val = ctrl.step(pts, 82.0)
        self.assertFalse(ctrl.emergency_active)
        self.assertLessEqual(val, 100.0)


class TestHardwareAndDemo(unittest.TestCase):
    def test_mock_desktop_hwmon_discovery(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            h0 = root / "hwmon0"
            h0.mkdir()
            (h0 / "name").write_text("nct6775\n")
            (h0 / "fan1_input").write_text("1420\n")
            (h0 / "fan1_label").write_text("CPU Fan\n")
            (h0 / "pwm1").write_text("128\n")
            (h0 / "pwm1_enable").write_text("1\n")
            (h0 / "temp1_input").write_text("47500\n")
            (h0 / "temp1_label").write_text("Package id 0\n")

            h1 = root / "hwmon1"
            h1.mkdir()
            (h1 / "name").write_text("coretemp\n")
            (h1 / "temp1_input").write_text("54000\n")
            (h1 / "temp1_label").write_text("Package id 0\n")
            (h1 / "temp2_input").write_text("51000\n")
            (h1 / "temp2_label").write_text("Core 0\n")
            (h1 / "temp3_input").write_text("57000\n")
            (h1 / "temp3_label").write_text("Core 1\n")

            backend = LinuxHardwareBackend(hwmon_root=root)
            snap = backend.read_snapshot()

            self.assertEqual(len(snap.fans), 1)
            fan = snap.fans[0]
            self.assertEqual(fan.name, "Ventilador CPU")
            self.assertEqual(fan.rpm, 1420)
            self.assertTrue(fan.supports_pwm)
            self.assertEqual(fan.mode, "manual")
            self.assertAlmostEqual(fan.percent, 50.2, delta=0.5)

            labels = [s.label for s in snap.temps]
            self.assertIn("CPU Paquete", labels)
            self.assertTrue(any("CPU Núcleos" in lbl for lbl in labels))

    def test_real_cachyos_hwmon_reads_cleanly(self) -> None:
        backend = LinuxHardwareBackend()
        snap = backend.read_snapshot()
        self.assertFalse(snap.is_demo)
        self.assertGreater(len(snap.temps), 0)

    def test_demo_backend_profiles_and_manual(self) -> None:
        demo = DemoHardwareBackend()
        snap = demo.read_snapshot()
        self.assertEqual(len(snap.fans), 3)
        self.assertEqual(len(snap.temps), 4)

        ok, _ = demo.apply_profile("max", snap.fans[0], snap)
        self.assertTrue(ok)
        ok, _ = demo.set_manual_percent(snap.fans[0], 75.0)
        self.assertTrue(ok)

    def test_config_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg_path = Path(tmp) / "config.json"
            cfg = AeroConfig(theme="light", language="en", active_profile="silent", hysteresis_c=5.0)
            cfg.set_curve_tuples(CURVE_PRESETS["quiet"])
            cfg.save(cfg_path)

            loaded = AeroConfig.load(cfg_path)
            self.assertEqual(loaded.theme, "light")
            self.assertEqual(loaded.language, "en")
            self.assertEqual(loaded.active_profile, "silent")
            self.assertEqual(loaded.hysteresis_c, 5.0)
            self.assertEqual(loaded.get_curve_tuples(), CURVE_PRESETS["quiet"])

    def test_i18n_spanish_and_english_parity(self) -> None:
        self.assertEqual(set(STRINGS["es"].keys()), set(STRINGS["en"].keys()))
        self.assertEqual(tr("es", "profile_silent"), "Silencio")
        self.assertEqual(tr("en", "profile_silent"), "Silent")

        demo = DemoHardwareBackend()
        snap_es = demo.read_snapshot(lang="es")
        snap_en = demo.read_snapshot(lang="en")
        self.assertEqual(snap_es.fans[0].name, "Ventilador CPU")
        self.assertEqual(snap_en.fans[0].name, "CPU Fan")
        self.assertEqual(snap_es.temps[0].label, "CPU Paquete")
        self.assertEqual(snap_en.temps[0].label, "CPU Package")


class TestHelperSecurityAllowlist(unittest.TestCase):
    def setUp(self) -> None:
        self.helper = _load_helper_module()

    def test_valid_sysfs_paths_allowed(self) -> None:
        valid_cases = [
            ("/sys/class/hwmon/hwmon4/pwm1_enable", "2"),
            ("/sys/class/hwmon/hwmon4/pwm1_enable", "0"),
            ("/sys/class/hwmon/hwmon2/pwm3", "0"),
            ("/sys/class/hwmon/hwmon2/pwm3", "255"),
            ("/sys/devices/platform/asus-nb-wmi/throttle_thermal_policy", "1"),
            ("/sys/firmware/acpi/platform_profile", "performance"),
        ]
        for path, val in valid_cases:
            ok, reason = self.helper.validate_operation(path, val)
            self.assertTrue(ok, f"Expected valid for {path}={val}, got: {reason}")

    def test_malicious_or_out_of_range_rejected(self) -> None:
        bad_cases = [
            ("/etc/passwd", "1"),
            ("/sys/class/hwmon/hwmon4/../../etc/shadow", "0"),
            ("/sys/class/hwmon/hwmon4/pwm1", "256"),
            ("/sys/class/hwmon/hwmon4/pwm1", "-1"),
            ("/sys/class/hwmon/hwmon4/pwm1_enable", "9"),
            ("/sys/devices/platform/asus-nb-wmi/throttle_thermal_policy", "5"),
            ("/sys/firmware/acpi/platform_profile", "arbitrary_cmd"),
            ("/sys/class/hwmon/hwmon4/fan1_input", "1000"),
        ]
        for path, val in bad_cases:
            ok, _ = self.helper.validate_operation(path, val)
            self.assertFalse(ok, f"Expected REJECT for {path}={val}")


    def test_paypal_donation_url_builder(self) -> None:
        self.assertEqual(DEVELOPER_PAYPAL_EMAIL, "ormayjcapote@gmail.com")
        url_free = build_paypal_donate_url(lang="es")
        self.assertIn("paypal.com/donate/", url_free)
        self.assertIn("ormayjcapote%40gmail.com", url_free)
        self.assertNotIn("amount=", url_free)

        url_fixed = build_paypal_donate_url(5, lang="en")
        self.assertIn("amount=5", url_fixed)
        self.assertIn("Donation+to+Aero", url_fixed)


if __name__ == "__main__":
    unittest.main()

"""Application lifecycle and optional headless daemon runner for Aero."""

from __future__ import annotations

import argparse
import signal
import sys
import time
from pathlib import Path

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, Gtk  # noqa: E402

from aero import __app_id__, __app_name__  # noqa: E402
from aero.config import AeroConfig  # noqa: E402
from aero.curve import CurveController  # noqa: E402
from aero.hardware import LinuxHardwareBackend  # noqa: E402
from aero.window import AeroWindow  # noqa: E402

ICONS_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"


class AeroApplication(Adw.Application):
    """Main Libadwaita / GTK4 application class for Aero."""

    def __init__(self, demo_override: bool = False, lang_override: str | None = None) -> None:
        super().__init__(
            application_id=__app_id__,
            flags=Gio.ApplicationFlags.FLAGS_NONE,
        )
        self.demo_override = demo_override
        self.lang_override = lang_override
        self._window: AeroWindow | None = None

    def do_activate(self) -> None:
        if self._window is None:
            # Register bundled icons in GTK icon theme search path
            display = Gdk.Display.get_default()
            if display is not None:
                theme = Gtk.IconTheme.get_for_display(display)
                theme.add_search_path(str(ICONS_DIR))

            config = AeroConfig.load()
            if self.demo_override:
                config.demo_mode = True
            if self.lang_override in ("es", "en"):
                config.language = self.lang_override
            self._window = AeroWindow(self, config)
            self._window.set_icon_name(__app_id__)
        self._window.present()


def run_daemon() -> int:
    """Headless systemd daemon mode: applies saved custom curve or thermal profile safely."""
    config = AeroConfig.load()
    backend = LinuxHardwareBackend()
    ctrl = CurveController(
        hysteresis_c=config.hysteresis_c,
        emergency_temp_c=config.emergency_temp_c,
    )
    running = True

    def _stop(_sig, _frame) -> None:
        nonlocal running
        running = False

    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    print(f"[{__app_name__} daemon] Iniciado (perfil={config.active_profile}, curva={config.curve_enabled})")
    last_duty: int | None = None

    while running:
        snap = backend.read_snapshot()
        fan = snap.fans[0] if snap.fans else None
        if config.curve_enabled and fan and fan.supports_pwm and snap.temps:
            sensor = next((s for s in snap.temps if s.id == config.curve_sensor_id), snap.temps[0])
            duty = int(round(ctrl.step(config.get_curve_tuples(), sensor.temp_c)))
            if last_duty is None or abs(duty - last_duty) >= 2:
                ok, msg = backend.set_manual_percent(fan, float(duty))
                if ok:
                    last_duty = duty
                else:
                    print(f"[{__app_name__} daemon] Aviso: {msg}", file=sys.stderr)
        time.sleep(max(0.5, config.poll_interval_ms / 1000.0))

    # Safety: restore automatic EC fan control on daemon stop
    if config.restore_auto_on_exit:
        snap = backend.read_snapshot()
        fan = snap.fans[0] if snap.fans else None
        backend.apply_profile("auto", fan, snap)
        print(f"[{__app_name__} daemon] Control automático restaurado al salir.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="aero-fan-control",
        description="Aero — Control de ventiladores estilo Apple para CachyOS Linux.",
    )
    parser.add_argument(
        "--demo",
        action="store_true",
        help="Iniciar en Modo Simulación interactivo (3 ventiladores PWM virtuales).",
    )
    parser.add_argument(
        "--daemon",
        action="store_true",
        help="Run in background service mode applying the saved fan curve.",
    )
    parser.add_argument(
        "--lang",
        choices=("es", "en"),
        default=None,
        help="Interface language (es = Español, en = English).",
    )
    args, remaining = parser.parse_known_args(argv)

    if args.daemon:
        return run_daemon()

    app = AeroApplication(demo_override=args.demo, lang_override=args.lang)
    return app.run([sys.argv[0], *remaining])

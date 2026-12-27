"""Main Apple-inspired GTK4 / Libadwaita window for Aero Fan Control (ES & EN)."""

from __future__ import annotations

import threading
import webbrowser
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, GLib, Gtk  # noqa: E402

from aero import (  # noqa: E402
    DEVELOPER_PAYPAL_EMAIL,
    __app_name__,
    __version__,
    build_paypal_donate_url,
)
from aero.config import CURVE_PRESETS, AeroConfig  # noqa: E402
from aero.curve import CurveController  # noqa: E402
from aero.hardware import (  # noqa: E402
    DemoHardwareBackend,
    FanInfo,
    LinuxHardwareBackend,
    TelemetrySnapshot,
    TempSensor,
)
from aero.i18n import normalize_language, tr  # noqa: E402
from aero.styles import DARK_CSS, LIGHT_CSS  # noqa: E402
from aero.widgets import FanCurveEditorWidget, SparklineWidget, TurbineGaugeWidget  # noqa: E402

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets" / "icons"

PROFILE_KEYS: Tuple[str, ...] = ("auto", "silent", "balanced", "performance", "max")
PRESET_KEYS: Tuple[str, ...] = ("quiet", "balanced", "performance")


def _temp_pill_style(temp_c: float, lang: str) -> Tuple[str, str]:
    if temp_c >= 80.0:
        return tr(lang, "temp_high"), "aero-pill-red"
    if temp_c >= 64.0:
        return tr(lang, "temp_warm"), "aero-pill-orange"
    return tr(lang, "temp_optimal"), "aero-pill-green"


def _mode_label(mode: str, profile: str, lang: str) -> str:
    if mode == "max" or profile == "max":
        return tr(lang, "mode_max")
    if profile == "curve":
        return tr(lang, "mode_curve")
    if mode == "manual" or profile == "manual":
        return tr(lang, "mode_manual")
    key_map = {
        "silent": "mode_silent",
        "balanced": "mode_balanced",
        "performance": "mode_performance",
        "auto": "mode_auto",
    }
    return tr(lang, key_map.get(profile, "mode_default"))


class AeroWindow(Adw.ApplicationWindow):
    """Apple macOS Sequoia-aesthetic fan & thermal control window with live ES/EN i18n."""

    def __init__(self, app: Adw.Application, config: AeroConfig) -> None:
        config.language = normalize_language(config.language)
        super().__init__(application=app, title=tr(config.language, "window_title"))
        self.set_default_size(1120, 740)
        self.set_size_request(860, 600)
        self.add_css_class("aero-window")

        self.config = config
        self.real_backend = LinuxHardwareBackend()
        self.demo_backend = DemoHardwareBackend()
        self.curve_ctrl = CurveController(
            hysteresis_c=self.config.hysteresis_c,
            emergency_temp_c=self.config.emergency_temp_c,
        )

        self._snapshot: Optional[TelemetrySnapshot] = None
        self._selected_fan_id: Optional[str] = None
        self._css_provider = Gtk.CssProvider()
        self._slider_guard = False
        self._slider_debounce_id: Optional[int] = None
        self._busy_applying = False
        self._last_curve_applied_pct: Optional[int] = None

        # Dynamic widget maps so we update in-place without flickering
        self._fan_rows: Dict[str, Dict[str, Gtk.Widget]] = {}
        self._quick_temp_rows: Dict[str, Dict[str, Gtk.Label]] = {}
        self._sensor_cards: Dict[str, Dict[str, object]] = {}
        self._profile_buttons: Dict[str, Gtk.Button] = {}
        self._preset_buttons: Dict[str, Gtk.Button] = {}
        self._hyst_buttons: Dict[float, Gtk.Button] = {}
        self._sensor_ids_in_dropdown: List[str] = []

        Gtk.StyleContext.add_provider_for_display(
            Gdk.Display.get_default(),
            self._css_provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
        )

        self._build_ui()
        self._apply_theme(self.config.theme == "dark")
        self._apply_language_texts()

        # Initial telemetry read + periodic polling
        self._poll_telemetry()
        self._poll_source_id = GLib.timeout_add(self.config.poll_interval_ms, self._poll_telemetry)

        self.connect("close-request", self._on_close_request)

    @property
    def lang(self) -> str:
        return self.config.language

    def t(self, key: str, **kwargs) -> str:
        return tr(self.lang, key, **kwargs)

    @property
    def backend(self):
        return self.demo_backend if self.config.demo_mode else self.real_backend

    def _build_ui(self) -> None:
        self.toast_overlay = Adw.ToastOverlay()
        self.set_content(self.toast_overlay)

        root_vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        self.toast_overlay.set_child(root_vbox)

        # --- Apple Unified Header Bar ---
        header = Adw.HeaderBar()
        header.add_css_class("aero-header")
        header.set_show_end_title_buttons(True)
        header.set_show_start_title_buttons(True)

        title_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        title_lbl = Gtk.Label(label=__app_name__)
        title_lbl.add_css_class("aero-card-title")
        self.header_status_pill = Gtk.Label()
        self.header_status_pill.add_css_class("aero-pill")
        self.header_status_pill.add_css_class("aero-pill-blue")
        title_box.append(title_lbl)
        title_box.append(self.header_status_pill)
        header.set_title_widget(title_box)

        # Demo / Hardware mode switch pill
        self.demo_btn = Gtk.Button()
        self.demo_btn.add_css_class("aero-header-btn")
        self.demo_btn.connect("clicked", self._on_toggle_demo)
        header.pack_start(self.demo_btn)

        # Restore Auto button
        self.restore_btn = Gtk.Button()
        self.restore_btn.add_css_class("aero-header-btn")
        self.restore_btn.connect("clicked", lambda _b: self._select_profile("auto"))
        header.pack_end(self.restore_btn)

        # Theme toggle button (macOS Dark / Light)
        self.theme_btn = Gtk.Button()
        self.theme_btn.add_css_class("aero-header-btn")
        self.theme_btn.connect("clicked", self._on_toggle_theme)
        header.pack_end(self.theme_btn)

        # Live Language Switcher Pill (ES / EN)
        self.lang_btn = Gtk.Button()
        self.lang_btn.add_css_class("aero-header-btn")
        self.lang_btn.connect("clicked", self._on_toggle_language)
        header.pack_end(self.lang_btn)

        # Apple-style subtle Donate button in header
        self.donate_btn = Gtk.Button()
        self.donate_btn.add_css_class("aero-donate-btn")
        self.donate_btn.connect("clicked", lambda _b: self.show_donate_dialog())
        header.pack_end(self.donate_btn)

        root_vbox.append(header)

        # --- Main Two-Column Split (Sidebar + Bento Dashboard) ---
        split = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=0)
        split.set_vexpand(True)
        split.set_hexpand(True)
        root_vbox.append(split)

        # Left Frosted Sidebar
        sidebar = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        sidebar.add_css_class("aero-sidebar")
        sidebar.set_size_request(268, -1)
        sidebar_inner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        sidebar_inner.set_margin_top(18)
        sidebar_inner.set_margin_bottom(16)
        sidebar_inner.set_margin_start(14)
        sidebar_inner.set_margin_end(14)
        sidebar_inner.set_vexpand(True)
        sidebar.append(sidebar_inner)
        split.append(sidebar)

        # Brand identity header with our custom Apple squircle icon
        brand_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        brand_row.set_margin_bottom(4)
        icon_path = ASSETS_DIR / "org.cachyos.aero-64.png"
        if icon_path.exists():
            brand_icon = Gtk.Image.new_from_file(str(icon_path))
            brand_icon.set_pixel_size(44)
            brand_row.append(brand_icon)

        brand_text = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        brand_text.set_valign(Gtk.Align.CENTER)
        b_title = Gtk.Label(label=__app_name__, xalign=0.0)
        b_title.add_css_class("aero-brand-title")
        self.brand_sub_lbl = Gtk.Label(xalign=0.0)
        self.brand_sub_lbl.add_css_class("aero-brand-sub")
        brand_text.append(b_title)
        brand_text.append(self.brand_sub_lbl)
        brand_row.append(brand_text)
        sidebar_inner.append(brand_row)

        # Fans section
        self.fans_hdr_lbl = Gtk.Label(xalign=0.0)
        self.fans_hdr_lbl.add_css_class("aero-section-label")
        sidebar_inner.append(self.fans_hdr_lbl)

        self.fans_list_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        sidebar_inner.append(self.fans_list_box)

        # Quick thermal summary in sidebar
        self.temps_hdr_lbl = Gtk.Label(xalign=0.0)
        self.temps_hdr_lbl.add_css_class("aero-section-label")
        sidebar_inner.append(self.temps_hdr_lbl)

        self.quick_temps_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.quick_temps_box.set_margin_start(6)
        self.quick_temps_box.set_margin_end(6)
        sidebar_inner.append(self.quick_temps_box)

        # Spacer pushing footer to bottom
        spacer = Gtk.Box()
        spacer.set_vexpand(True)
        sidebar_inner.append(spacer)

        # System metadata card at bottom of sidebar
        sys_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        sys_card.add_css_class("aero-sidebar-footer")
        self.sys_distro_lbl = Gtk.Label(label="CachyOS Linux", xalign=0.0)
        self.sys_distro_lbl.add_css_class("aero-fan-row-name")
        self.sys_kernel_lbl = Gtk.Label(label="Kernel —", xalign=0.0)
        self.sys_kernel_lbl.add_css_class("aero-fan-row-meta")
        self.sys_kernel_lbl.set_ellipsize(3)
        self.sys_driver_lbl = Gtk.Label(label="", xalign=0.0)
        self.sys_driver_lbl.add_css_class("aero-fan-row-meta")
        sys_card.append(self.sys_distro_lbl)
        sys_card.append(self.sys_kernel_lbl)
        sys_card.append(self.sys_driver_lbl)

        self.sidebar_donate_btn = Gtk.Button()
        self.sidebar_donate_btn.add_css_class("aero-donate-btn")
        self.sidebar_donate_btn.set_margin_top(6)
        self.sidebar_donate_btn.connect("clicked", lambda _b: self.show_donate_dialog())
        sys_card.append(self.sidebar_donate_btn)

        sidebar_inner.append(sys_card)

        # --- Right Scrollable Apple Bento Canvas ---
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.set_hexpand(True)
        scroll.set_vexpand(True)
        scroll.add_css_class("aero-main-bg")
        split.append(scroll)

        main_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18)
        main_col.set_margin_top(22)
        main_col.set_margin_bottom(24)
        main_col.set_margin_start(24)
        main_col.set_margin_end(24)
        scroll.set_child(main_col)

        # 1) HERO FAN CONTROL CARD
        hero_card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=24)
        hero_card.add_css_class("aero-card")
        main_col.append(hero_card)

        self.turbine_gauge = TurbineGaugeWidget(size=188)
        self.turbine_gauge.set_valign(Gtk.Align.CENTER)
        hero_card.append(self.turbine_gauge)

        hero_right = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        hero_right.set_hexpand(True)
        hero_right.set_valign(Gtk.Align.CENTER)
        hero_card.append(hero_right)

        # Top row: Fan title + status pill
        hero_top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.hero_fan_name = Gtk.Label(xalign=0.0)
        self.hero_fan_name.add_css_class("aero-card-title")
        self.hero_fan_name.set_hexpand(True)
        self.hero_mode_pill = Gtk.Label()
        self.hero_mode_pill.add_css_class("aero-pill")
        self.hero_mode_pill.add_css_class("aero-pill-blue")
        hero_top.append(self.hero_fan_name)
        hero_top.append(self.hero_mode_pill)
        hero_right.append(hero_top)

        # Giant Apple tabular RPM readout
        rpm_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        self.hero_rpm_lbl = Gtk.Label(label="0", xalign=0.0)
        self.hero_rpm_lbl.add_css_class("aero-hero-rpm")
        rpm_unit = Gtk.Label(label="RPM", xalign=0.0)
        rpm_unit.add_css_class("aero-hero-unit")
        rpm_unit.set_valign(Gtk.Align.END)

        self.hero_chip_lbl = Gtk.Label(label="", xalign=1.0)
        self.hero_chip_lbl.add_css_class("aero-card-subtitle")
        self.hero_chip_lbl.set_hexpand(True)
        self.hero_chip_lbl.set_valign(Gtk.Align.END)
        self.hero_chip_lbl.set_margin_bottom(8)

        rpm_row.append(self.hero_rpm_lbl)
        rpm_row.append(rpm_unit)
        rpm_row.append(self.hero_chip_lbl)
        hero_right.append(rpm_row)

        # Apple Segmented Control for Thermal Profiles
        seg_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=3)
        seg_box.add_css_class("aero-segmented")
        seg_box.set_homogeneous(True)
        for key in PROFILE_KEYS:
            btn = Gtk.Button()
            btn.add_css_class("aero-seg-btn")
            btn.connect("clicked", lambda _b, k=key: self._select_profile(k))
            seg_box.append(btn)
            self._profile_buttons[key] = btn
        hero_right.append(seg_box)

        # Apple Control Center Manual PWM Slider
        slider_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        slider_hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.manual_pwm_lbl = Gtk.Label(xalign=0.0)
        self.manual_pwm_lbl.add_css_class("aero-card-subtitle")
        self.manual_pwm_lbl.set_hexpand(True)
        self.slider_val_lbl = Gtk.Label(label=f"{self.config.manual_percent}%", xalign=1.0)
        self.slider_val_lbl.add_css_class("aero-fan-row-name")
        self.slider_val_lbl.add_css_class("tabular")
        slider_hdr.append(self.manual_pwm_lbl)
        slider_hdr.append(self.slider_val_lbl)
        slider_box.append(slider_hdr)

        self.manual_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 1)
        self.manual_scale.add_css_class("aero-slider")
        self.manual_scale.set_draw_value(False)
        self.manual_scale.set_value(self.config.manual_percent)
        self.manual_scale.connect("value-changed", self._on_slider_changed)
        slider_box.append(self.manual_scale)

        self.ec_notice_lbl = Gtk.Label(xalign=0.0, wrap=True)
        self.ec_notice_lbl.add_css_class("aero-info-banner")
        self.ec_notice_lbl.set_visible(False)
        slider_box.append(self.ec_notice_lbl)

        hero_right.append(slider_box)

        # 2) INTERACTIVE THERMAL FAN CURVE CARD
        curve_card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        curve_card.add_css_class("aero-card")
        main_col.append(curve_card)

        curve_hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        c_title_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        c_title_box.set_hexpand(True)
        self.curve_title_lbl = Gtk.Label(xalign=0.0)
        self.curve_title_lbl.add_css_class("aero-card-title")
        self.curve_sub_lbl = Gtk.Label(xalign=0.0)
        self.curve_sub_lbl.add_css_class("aero-card-subtitle")
        c_title_box.append(self.curve_title_lbl)
        c_title_box.append(self.curve_sub_lbl)
        curve_hdr.append(c_title_box)

        # Sensor selector dropdown
        self.sensor_dropdown = Gtk.DropDown.new_from_strings([self.t("sensor_cpu_pkg")])
        self.sensor_dropdown.set_valign(Gtk.Align.CENTER)
        self.sensor_dropdown.connect("notify::selected", self._on_curve_sensor_changed)
        curve_hdr.append(self.sensor_dropdown)

        # Active Curve Switch
        sw_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        sw_box.set_valign(Gtk.Align.CENTER)
        self.curve_enable_lbl = Gtk.Label()
        self.curve_enable_lbl.add_css_class("aero-card-subtitle")
        self.curve_switch = Gtk.Switch()
        self.curve_switch.add_css_class("aero-switch")
        self.curve_switch.set_active(self.config.curve_enabled)
        self.curve_switch.connect("state-set", self._on_curve_switch)
        sw_box.append(self.curve_enable_lbl)
        sw_box.append(self.curve_switch)
        curve_hdr.append(sw_box)
        curve_card.append(curve_hdr)

        # Cairo interactive curve canvas
        self.curve_editor = FanCurveEditorWidget(
            points=self.config.get_curve_tuples(),
            on_change=self._on_curve_edited,
        )
        curve_card.append(self.curve_editor)

        # Curve footer: Presets + Hysteresis + Thermal Safety indicator
        curve_footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        presets_box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        for preset_key in PRESET_KEYS:
            pbtn = Gtk.Button()
            pbtn.add_css_class("aero-chip-btn")
            pbtn.connect("clicked", lambda _b, k=preset_key: self._apply_curve_preset(k))
            presets_box.append(pbtn)
            self._preset_buttons[preset_key] = pbtn
        curve_footer.append(presets_box)

        f_spacer = Gtk.Box()
        f_spacer.set_hexpand(True)
        curve_footer.append(f_spacer)

        self.hyst_lbl = Gtk.Label()
        self.hyst_lbl.add_css_class("aero-card-subtitle")
        curve_footer.append(self.hyst_lbl)

        for hv in (2.0, 3.0, 5.0):
            hb = Gtk.Button(label=f"{int(hv)}°C")
            hb.add_css_class("aero-chip-btn")
            if abs(self.config.hysteresis_c - hv) < 0.2:
                hb.add_css_class("active")
            hb.connect("clicked", lambda _b, val=hv: self._set_hysteresis(val))
            curve_footer.append(hb)
            self._hyst_buttons[hv] = hb

        self.safety_pill = Gtk.Label()
        self.safety_pill.add_css_class("aero-pill")
        self.safety_pill.add_css_class("aero-pill-red")
        curve_footer.append(self.safety_pill)

        curve_card.append(curve_footer)

        # 3) THERMAL SENSORS BENTO GRID
        self.sensors_hdr_lbl = Gtk.Label(xalign=0.0)
        self.sensors_hdr_lbl.add_css_class("aero-section-label")
        main_col.append(self.sensors_hdr_lbl)

        self.sensors_flow = Gtk.FlowBox()
        self.sensors_flow.set_selection_mode(Gtk.SelectionMode.NONE)
        self.sensors_flow.set_homogeneous(True)
        self.sensors_flow.set_max_children_per_line(2)
        self.sensors_flow.set_min_children_per_line(2)
        self.sensors_flow.set_column_spacing(14)
        self.sensors_flow.set_row_spacing(14)
        main_col.append(self.sensors_flow)

        self._refresh_profile_buttons()

    def _apply_language_texts(self) -> None:
        """Apply current language ('es' or 'en') to every UI label, button, and tooltip."""
        self.set_title(self.t("window_title"))
        self.brand_sub_lbl.set_label(self.t("brand_subtitle", version=__version__))

        self.demo_btn.set_tooltip_text(self.t("tip_demo"))
        self._refresh_demo_button()

        self.restore_btn.set_label(self.t("btn_restore_auto"))
        self.restore_btn.set_tooltip_text(self.t("tip_restore_auto"))

        self.theme_btn.set_label(
            self.t("btn_theme_light") if self.config.theme == "dark" else self.t("btn_theme_dark")
        )
        self.theme_btn.set_tooltip_text(self.t("tip_theme"))

        self.lang_btn.set_label(self.t("btn_lang_switch"))
        self.lang_btn.set_tooltip_text(self.t("tip_lang"))

        self.donate_btn.set_label(self.t("btn_donate_header"))
        self.donate_btn.set_tooltip_text(self.t("tip_donate", email=DEVELOPER_PAYPAL_EMAIL))
        self.sidebar_donate_btn.set_label(self.t("btn_donate_sidebar"))

        self.fans_hdr_lbl.set_label(self.t("sec_fans"))
        self.temps_hdr_lbl.set_label(self.t("sec_thermal_summary"))
        self.sensors_hdr_lbl.set_label(self.t("sec_sensors_realtime"))

        for key, btn in self._profile_buttons.items():
            btn.set_label(self.t(f"profile_{key}"))

        self.manual_pwm_lbl.set_label(self.t("manual_pwm_label"))
        self.ec_notice_lbl.set_label(self.t("ec_notice"))

        self.curve_title_lbl.set_label(self.t("curve_title"))
        self.curve_sub_lbl.set_label(self.t("curve_subtitle"))
        self.curve_enable_lbl.set_label(self.t("curve_enable"))

        for key, btn in self._preset_buttons.items():
            btn.set_label(self.t(f"preset_{key}"))

        self.hyst_lbl.set_label(self.t("hysteresis_label"))
        self.safety_pill.set_label(self.t("safety_pill", temp=int(self.config.emergency_temp_c)))

    def _on_toggle_language(self, _btn: Gtk.Button) -> None:
        self.config.language = "en" if self.config.language == "es" else "es"
        self.config.save()
        self._apply_language_texts()
        # Force dropdown labels to refresh in the new language
        self._sensor_ids_in_dropdown.clear()
        self._poll_telemetry()
        self._show_toast(self.t("toast_lang_changed"))

    def _apply_theme(self, dark: bool) -> None:
        self.config.theme = "dark" if dark else "light"
        style_mgr = Adw.StyleManager.get_default()
        style_mgr.set_color_scheme(
            Adw.ColorScheme.FORCE_DARK if dark else Adw.ColorScheme.FORCE_LIGHT
        )
        css = DARK_CSS if dark else LIGHT_CSS
        self._css_provider.load_from_string(css)
        self.theme_btn.set_label(self.t("btn_theme_light") if dark else self.t("btn_theme_dark"))
        self.turbine_gauge.set_theme(dark)
        self.curve_editor.set_theme(dark)
        for info in self._sensor_cards.values():
            spark = info["spark"]
            if isinstance(spark, SparklineWidget):
                spark.set_theme(dark)

    def _show_toast(self, message: str, timeout: int = 3) -> None:
        toast = Adw.Toast.new(message)
        toast.set_timeout(timeout)
        self.toast_overlay.add_toast(toast)

    def show_donate_dialog(self) -> Gtk.Window:
        """Open an Apple-styled modal sheet for supporting the developer via PayPal."""
        dialog = Adw.Window(
            transient_for=self,
            modal=True,
            title=self.t("donate_window_title"),
            resizable=False,
        )
        dialog.set_default_size(430, -1)
        dialog.add_css_class("aero-window")

        outer = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=0)
        dialog.set_content(outer)

        hdr = Adw.HeaderBar()
        hdr.add_css_class("aero-header")
        hdr.set_show_end_title_buttons(True)
        hdr.set_title_widget(Gtk.Label(label=self.t("donate_header")))
        outer.append(hdr)

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        body.set_margin_top(20)
        body.set_margin_bottom(22)
        body.set_margin_start(24)
        body.set_margin_end(24)
        outer.append(body)

        icon_path = ASSETS_DIR / "org.cachyos.aero-128.png"
        if icon_path.exists():
            icon_img = Gtk.Image.new_from_file(str(icon_path))
            icon_img.set_pixel_size(72)
            icon_img.set_halign(Gtk.Align.CENTER)
            body.append(icon_img)

        title = Gtk.Label(label=self.t("donate_heading"))
        title.add_css_class("aero-brand-title")
        title.set_halign(Gtk.Align.CENTER)
        body.append(title)

        desc = Gtk.Label(
            label=self.t("donate_desc"),
            wrap=True,
            justify=Gtk.Justification.CENTER,
        )
        desc.add_css_class("aero-card-subtitle")
        desc.set_max_width_chars(44)
        body.append(desc)

        selected_amount: List[Optional[int]] = [5]
        amount_options: List[Tuple[Optional[int], str]] = [
            (3, "$3"),
            (5, "$5"),
            (10, "$10"),
            (None, self.t("donate_amount_free")),
        ]
        amt_bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=3)
        amt_bar.add_css_class("aero-segmented")
        amt_bar.set_homogeneous(True)
        amt_buttons: List[Tuple[Optional[int], Gtk.Button]] = []

        def _pick_amount(val: Optional[int]) -> None:
            selected_amount[0] = val
            for opt_val, b in amt_buttons:
                if opt_val == val:
                    b.add_css_class("active")
                else:
                    b.remove_css_class("active")

        for opt_val, opt_lbl in amount_options:
            btn = Gtk.Button(label=opt_lbl)
            btn.add_css_class("aero-seg-btn")
            if opt_val == selected_amount[0]:
                btn.add_css_class("active")
            btn.connect("clicked", lambda _b, v=opt_val: _pick_amount(v))
            amt_bar.append(btn)
            amt_buttons.append((opt_val, btn))
        body.append(amt_bar)

        paypal_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        paypal_row.add_css_class("aero-paypal-box")

        email_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        email_col.set_hexpand(True)
        pp_lbl = Gtk.Label(label=self.t("donate_paypal_label"), xalign=0.0)
        pp_lbl.add_css_class("aero-brand-sub")
        pp_email = Gtk.Label(label=DEVELOPER_PAYPAL_EMAIL, xalign=0.0, selectable=True)
        pp_email.add_css_class("aero-mono")
        email_col.append(pp_lbl)
        email_col.append(pp_email)
        paypal_row.append(email_col)

        def _copy_email(_btn: Gtk.Button) -> None:
            display = Gdk.Display.get_default()
            if display is not None:
                display.get_clipboard().set(DEVELOPER_PAYPAL_EMAIL)
            self._show_toast(self.t("toast_copied", email=DEVELOPER_PAYPAL_EMAIL))

        copy_btn = Gtk.Button(label=self.t("donate_copy"))
        copy_btn.add_css_class("aero-chip-btn")
        copy_btn.set_valign(Gtk.Align.CENTER)
        copy_btn.connect("clicked", _copy_email)
        paypal_row.append(copy_btn)
        body.append(paypal_row)

        def _open_paypal(_btn: Gtk.Button) -> None:
            url = build_paypal_donate_url(selected_amount[0], lang=self.lang)
            try:
                launcher = Gtk.UriLauncher.new(url)
                launcher.launch(dialog, None, None, None)
            except Exception:
                webbrowser.open(url)
            self._show_toast(self.t("toast_opening_paypal"))
            dialog.close()

        cta_btn = Gtk.Button(label=self.t("donate_cta"))
        cta_btn.add_css_class("aero-primary-btn")
        cta_btn.connect("clicked", _open_paypal)
        body.append(cta_btn)

        key_ctrl = Gtk.EventControllerKey.new()
        key_ctrl.connect(
            "key-pressed",
            lambda _c, keyval, _kc, _st: (dialog.close(), True)[1] if keyval == Gdk.KEY_Escape else False,
        )
        dialog.add_controller(key_ctrl)

        dialog.present()
        return dialog

    def _on_toggle_theme(self, _btn: Gtk.Button) -> None:
        self._apply_theme(self.config.theme != "dark")
        self.config.save()

    def _refresh_demo_button(self) -> None:
        if self.config.demo_mode:
            self.demo_btn.add_css_class("demo-active")
            self.demo_btn.set_label(self.t("btn_demo_on"))
            self.header_status_pill.set_label(self.t("status_demo"))
        else:
            self.demo_btn.remove_css_class("demo-active")
            self.demo_btn.set_label(self.t("btn_demo_off"))
            self.header_status_pill.set_label(self.t("status_real"))

    def _on_toggle_demo(self, _btn: Gtk.Button) -> None:
        self.config.demo_mode = not self.config.demo_mode
        self._selected_fan_id = None
        self._clear_dynamic_lists()
        self._refresh_demo_button()
        self.config.save()
        self._poll_telemetry()
        self._show_toast(self.t("toast_demo_on") if self.config.demo_mode else self.t("toast_demo_off"))

    def _clear_dynamic_lists(self) -> None:
        for child_map in (self._fan_rows, self._quick_temp_rows, self._sensor_cards):
            child_map.clear()
        for container in (self.fans_list_box, self.quick_temps_box):
            child = container.get_first_child()
            while child is not None:
                nxt = child.get_next_sibling()
                container.remove(child)
                child = nxt
        child = self.sensors_flow.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling()
            self.sensors_flow.remove(child)
            child = nxt
        self._sensor_ids_in_dropdown.clear()

    def _refresh_profile_buttons(self) -> None:
        active = self.config.active_profile
        for key, btn in self._profile_buttons.items():
            if key == active:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")

    def _get_selected_fan(self) -> Optional[FanInfo]:
        if not self._snapshot or not self._snapshot.fans:
            return None
        for f in self._snapshot.fans:
            if f.id == self._selected_fan_id:
                return f
        self._selected_fan_id = self._snapshot.fans[0].id
        return self._snapshot.fans[0]

    def _get_curve_sensor(self) -> Optional[TempSensor]:
        if not self._snapshot or not self._snapshot.temps:
            return None
        for s in self._snapshot.temps:
            if s.id == self.config.curve_sensor_id:
                return s
        return self._snapshot.temps[0]

    def _run_backend_async(self, fn, on_done=None) -> None:
        if self._busy_applying:
            return
        self._busy_applying = True

        def _worker() -> None:
            try:
                ok, msg = fn()
            except Exception as exc:
                ok, msg = False, str(exc)

            def _finish() -> bool:
                self._busy_applying = False
                if on_done:
                    on_done(ok, msg)
                self._poll_telemetry()
                return False

            GLib.idle_add(_finish)

        threading.Thread(target=_worker, daemon=True).start()

    def _select_profile(self, profile: str) -> None:
        if not self._snapshot:
            return
        self.config.active_profile = profile
        if self.config.curve_enabled:
            self.config.curve_enabled = False
            self.curve_switch.set_active(False)
        self._refresh_profile_buttons()
        self.config.save()

        fan = self._get_selected_fan()
        snap = self._snapshot
        backend = self.backend
        cur_lang = self.lang

        def _done(ok: bool, msg: str) -> None:
            self._show_toast(msg if ok else self.t("toast_warning", msg=msg), timeout=4)

        self._run_backend_async(lambda: backend.apply_profile(profile, fan, snap, lang=cur_lang), _done)

    def _on_slider_changed(self, scale: Gtk.Scale) -> None:
        val = int(round(scale.get_value()))
        self.slider_val_lbl.set_label(f"{val}%")
        if self._slider_guard:
            return
        self.config.manual_percent = val

        if self._slider_debounce_id is not None:
            GLib.source_remove(self._slider_debounce_id)
        delay = 40 if self.config.demo_mode else 320
        self._slider_debounce_id = GLib.timeout_add(delay, self._commit_manual_slider, val)

    def _commit_manual_slider(self, val: int) -> bool:
        self._slider_debounce_id = None
        fan = self._get_selected_fan()
        if not fan:
            return False

        self.config.active_profile = "manual"
        if self.config.curve_enabled:
            self.config.curve_enabled = False
            self.curve_switch.set_active(False)
        self._refresh_profile_buttons()
        self.config.save()

        backend = self.backend
        cur_lang = self.lang

        def _done(ok: bool, msg: str) -> None:
            if not ok or not self.config.demo_mode:
                self._show_toast(msg, timeout=3)

        self._run_backend_async(lambda: backend.set_manual_percent(fan, float(val), lang=cur_lang), _done)
        return False

    def _on_curve_edited(self, new_points: List[Tuple[float, float]]) -> None:
        self.config.set_curve_tuples(new_points)
        self.config.save()
        for btn in self._preset_buttons.values():
            btn.remove_css_class("active")

    def _apply_curve_preset(self, preset_key: str) -> None:
        pts = CURVE_PRESETS[preset_key]
        self.config.set_curve_tuples(pts)
        self.curve_editor.set_points(pts)
        self.config.save()
        for key, btn in self._preset_buttons.items():
            if key == preset_key:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")
        self._show_toast(self.t("toast_curve_loaded", name=self.t(f"preset_{preset_key}")))

    def _set_hysteresis(self, val: float) -> None:
        self.config.hysteresis_c = val
        self.curve_ctrl.hysteresis_c = val
        self.config.save()
        for hv, btn in self._hyst_buttons.items():
            if abs(hv - val) < 0.2:
                btn.add_css_class("active")
            else:
                btn.remove_css_class("active")

    def _on_curve_sensor_changed(self, dropdown: Gtk.DropDown, _pspec) -> None:
        idx = dropdown.get_selected()
        if 0 <= idx < len(self._sensor_ids_in_dropdown):
            self.config.curve_sensor_id = self._sensor_ids_in_dropdown[idx]
            self.config.save()

    def _on_curve_switch(self, _switch: Gtk.Switch, state: bool) -> bool:
        fan = self._get_selected_fan()
        if state and fan and not fan.supports_pwm and not self.config.demo_mode:
            self._show_toast(self.t("toast_curve_ec_only"), timeout=4)
            self.curve_switch.set_active(False)
            return True

        self.config.curve_enabled = state
        if state:
            self.config.active_profile = "curve"
            self.curve_ctrl.reset()
            self._last_curve_applied_pct = None
            self._show_toast(self.t("toast_curve_enabled"))
        else:
            self.config.active_profile = "auto"
        self._refresh_profile_buttons()
        self.config.save()
        return False

    def _select_fan(self, fan_id: str) -> None:
        self._selected_fan_id = fan_id
        for fid, widgets in self._fan_rows.items():
            box = widgets["box"]
            if fid == fan_id:
                box.add_css_class("selected")
            else:
                box.remove_css_class("selected")
        if self._snapshot:
            self._update_hero(self._snapshot)

    def _sync_fan_sidebar(self, fans: List[FanInfo]) -> None:
        if not fans:
            if "empty" not in self._fan_rows:
                empty_lbl = Gtk.Label(label=self.t("no_fans_sidebar"), xalign=0.0, wrap=True)
                empty_lbl.add_css_class("aero-card-subtitle")
                empty_lbl.set_margin_start(6)
                self.fans_list_box.append(empty_lbl)
                self._fan_rows["empty"] = {"box": empty_lbl}
            else:
                self._fan_rows["empty"]["box"].set_label(self.t("no_fans_sidebar"))
            return

        if "empty" in self._fan_rows:
            self.fans_list_box.remove(self._fan_rows.pop("empty")["box"])

        if self._selected_fan_id is None or not any(f.id == self._selected_fan_id for f in fans):
            self._selected_fan_id = fans[0].id

        for fan in fans:
            if fan.id not in self._fan_rows:
                row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
                row.add_css_class("aero-fan-row")
                if fan.id == self._selected_fan_id:
                    row.add_css_class("selected")

                click = Gtk.GestureClick.new()
                click.connect("released", lambda _g, _n, _x, _y, fid=fan.id: self._select_fan(fid))
                row.add_controller(click)

                left = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
                left.set_hexpand(True)
                name_lbl = Gtk.Label(label=fan.name, xalign=0.0)
                name_lbl.add_css_class("aero-fan-row-name")
                meta_lbl = Gtk.Label(label=f"{fan.rpm:,} RPM", xalign=0.0)
                meta_lbl.add_css_class("aero-fan-row-meta")
                left.append(name_lbl)
                left.append(meta_lbl)

                pct_pill = Gtk.Label(label=f"{int(round(fan.percent))}%")
                pct_pill.add_css_class("aero-pill")
                pct_pill.add_css_class("aero-pill-blue")
                pct_pill.set_valign(Gtk.Align.CENTER)

                row.append(left)
                row.append(pct_pill)
                self.fans_list_box.append(row)
                self._fan_rows[fan.id] = {
                    "box": row,
                    "name": name_lbl,
                    "meta": meta_lbl,
                    "pill": pct_pill,
                }

            widgets = self._fan_rows[fan.id]
            widgets["name"].set_label(fan.name)
            widgets["meta"].set_label(f"{fan.rpm:,} RPM · {fan.chip}")
            widgets["pill"].set_label(f"{int(round(fan.percent))}%")

    def _sync_sensors(self, temps: List[TempSensor]) -> None:
        ids = [s.id for s in temps]
        if ids and ids != self._sensor_ids_in_dropdown:
            self._sensor_ids_in_dropdown = ids
            self.sensor_dropdown.set_model(Gtk.StringList.new([s.label for s in temps]))
            if self.config.curve_sensor_id in ids:
                self.sensor_dropdown.set_selected(ids.index(self.config.curve_sensor_id))
            else:
                self.config.curve_sensor_id = ids[0]
                self.sensor_dropdown.set_selected(0)

        for sensor in temps:
            if sensor.id not in self._quick_temp_rows:
                qrow = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
                qlbl = Gtk.Label(label=sensor.label, xalign=0.0)
                qlbl.add_css_class("aero-fan-row-meta")
                qlbl.set_hexpand(True)
                qval = Gtk.Label(label=f"{sensor.temp_c:.1f}°C", xalign=1.0)
                qval.add_css_class("aero-fan-row-name")
                qval.add_css_class("tabular")
                qrow.append(qlbl)
                qrow.append(qval)
                self.quick_temps_box.append(qrow)
                self._quick_temp_rows[sensor.id] = {"lbl": qlbl, "val": qval}
            self._quick_temp_rows[sensor.id]["lbl"].set_label(sensor.label)
            self._quick_temp_rows[sensor.id]["val"].set_label(f"{sensor.temp_c:.1f}°C")

            if sensor.id not in self._sensor_cards:
                card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
                card.add_css_class("aero-card-compact")

                top = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                t_lbl = Gtk.Label(label=sensor.label, xalign=0.0)
                t_lbl.add_css_class("aero-fan-row-name")
                t_lbl.set_hexpand(True)

                pill = Gtk.Label()
                pill.add_css_class("aero-pill")
                pill.add_css_class("aero-pill-green")
                top.append(t_lbl)
                top.append(pill)
                card.append(top)

                mid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
                val_lbl = Gtk.Label(label=f"{sensor.temp_c:.1f}°", xalign=0.0)
                val_lbl.add_css_class("aero-temp-big")
                val_lbl.set_hexpand(True)

                meta_lbl = Gtk.Label(xalign=1.0)
                meta_lbl.add_css_class("aero-card-subtitle")
                meta_lbl.set_valign(Gtk.Align.END)
                meta_lbl.set_margin_bottom(5)
                mid.append(val_lbl)
                mid.append(meta_lbl)
                card.append(mid)

                spark = SparklineWidget()
                spark.set_theme(self.config.theme == "dark")
                card.append(spark)

                self.sensors_flow.append(card)
                self._sensor_cards[sensor.id] = {
                    "title": t_lbl,
                    "val": val_lbl,
                    "meta": meta_lbl,
                    "pill": pill,
                    "spark": spark,
                    "pill_cls": "aero-pill-green",
                }

            entry = self._sensor_cards[sensor.id]
            entry["title"].set_label(sensor.label)
            entry["val"].set_label(f"{sensor.temp_c:.1f}°C")
            meta_txt = (
                self.t("sensor_max_crit", crit=int(sensor.crit_c)) if sensor.crit_c else sensor.chip
            )
            entry["meta"].set_label(meta_txt)
            status_txt, status_cls = _temp_pill_style(sensor.temp_c, self.lang)
            pill = entry["pill"]
            pill.set_label(status_txt)
            if entry["pill_cls"] != status_cls:
                pill.remove_css_class(entry["pill_cls"])
                pill.add_css_class(status_cls)
                entry["pill_cls"] = status_cls
            entry["spark"].push_value(sensor.temp_c)

    def _update_hero(self, snap: TelemetrySnapshot) -> None:
        fan = self._get_selected_fan()
        if not fan:
            self.hero_fan_name.set_label(self.t("no_fan_hero"))
            self.hero_rpm_lbl.set_label("—")
            self.turbine_gauge.set_telemetry(0, 0, False)
            return

        self.hero_fan_name.set_label(fan.name)
        self.hero_rpm_lbl.set_label(f"{fan.rpm:,}")
        self.hero_chip_lbl.set_label(self.t("chip_max_rpm", chip=fan.chip, max_rpm=fan.max_rpm))

        mode_txt = _mode_label(fan.mode, self.config.active_profile, self.lang)
        self.hero_mode_pill.set_label(mode_txt)

        self.turbine_gauge.set_telemetry(fan.rpm, fan.percent, self.curve_ctrl.emergency_active)

        if self._slider_debounce_id is None and self.config.active_profile != "manual":
            self._slider_guard = True
            self.manual_scale.set_value(round(fan.percent))
            self._slider_guard = False

        can_pwm = fan.supports_pwm or self.config.demo_mode
        self.manual_scale.set_sensitive(can_pwm)
        self.ec_notice_lbl.set_visible(not can_pwm)

    def _poll_telemetry(self) -> bool:
        snap = self.backend.read_snapshot(lang=self.lang)
        self._snapshot = snap

        self.sys_distro_lbl.set_label(snap.distro_name)
        self.sys_kernel_lbl.set_label(f"Kernel {snap.kernel_release}")
        driver_desc = (
            self.t("driver_sim")
            if snap.is_demo
            else (
                self.t("driver_backend", backend=snap.platform_thermal.backend)
                if snap.platform_thermal.backend != "none"
                else self.t("driver_hwmon")
            )
        )
        self.sys_driver_lbl.set_label(driver_desc)

        self._sync_fan_sidebar(snap.fans)
        self._sync_sensors(snap.temps)
        self._update_hero(snap)

        curve_sensor = self._get_curve_sensor()
        cur_temp = curve_sensor.temp_c if curve_sensor else 45.0
        self.curve_editor.set_live_state(cur_temp, self.config.emergency_temp_c, self.config.curve_enabled)

        if self.config.curve_enabled:
            fan = self._get_selected_fan()
            if fan and (fan.supports_pwm or self.config.demo_mode):
                target = int(round(self.curve_ctrl.step(self.config.get_curve_tuples(), cur_temp)))
                if self._last_curve_applied_pct is None or abs(target - self._last_curve_applied_pct) >= 2:
                    self._last_curve_applied_pct = target
                    backend = self.backend
                    cur_lang = self.lang
                    self._run_backend_async(
                        lambda f=fan, p=target, l=cur_lang: backend.set_manual_percent(f, float(p), lang=l)
                    )

        return True

    def _on_close_request(self, _win: Gtk.Window) -> bool:
        if self._poll_source_id:
            GLib.source_remove(self._poll_source_id)
            self._poll_source_id = 0
        self.config.save()
        return False

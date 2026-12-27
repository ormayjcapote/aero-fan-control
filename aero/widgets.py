"""Bespoke Apple-aesthetic Cairo widgets for Aero: Animated Turbine Gauge, Curve Editor, Sparkline."""

from __future__ import annotations

import math
from collections import deque
from typing import Callable, Deque, List, Optional, Tuple

import cairo
import gi

gi.require_version("Gtk", "4.0")
from gi.repository import Gdk, Gtk  # noqa: E402

from aero.curve import evaluate_curve  # noqa: E402

CurvePoint = Tuple[float, float]


def _set_rounded_rect(cr: cairo.Context, x: float, y: float, w: float, h: float, r: float) -> None:
    r = min(r, w / 2.0, h / 2.0)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2, 0)
    cr.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    cr.arc(x + r, y + h - r, r, math.pi / 2, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3 * math.pi / 2)
    cr.close_path()


class TurbineGaugeWidget(Gtk.DrawingArea):
    """60fps Apple Watch / macOS Control Center inspired rotating turbine & duty ring gauge."""

    def __init__(self, size: int = 192) -> None:
        super().__init__()
        self.set_content_width(size)
        self.set_content_height(size)
        self.set_draw_func(self._on_draw)

        self._rpm: float = 0.0
        self._display_rpm: float = 0.0
        self._percent: float = 0.0
        self._display_percent: float = 0.0
        self._angle: float = 0.0
        self._dark: bool = True
        self._emergency: bool = False
        self._last_frame_us: Optional[int] = None

        self.add_tick_callback(self._on_tick)

    def set_theme(self, dark: bool) -> None:
        self._dark = dark
        self.queue_draw()

    def set_telemetry(self, rpm: int, percent: float, emergency: bool = False) -> None:
        self._rpm = max(0.0, float(rpm))
        self._percent = max(0.0, min(100.0, float(percent)))
        self._emergency = emergency

    def _on_tick(self, _widget: Gtk.Widget, frame_clock: Gdk.FrameClock) -> bool:
        now_us = frame_clock.get_frame_time()
        if self._last_frame_us is None:
            dt = 1.0 / 60.0
        else:
            dt = max(0.001, min(0.05, (now_us - self._last_frame_us) / 1_000_000.0))
        self._last_frame_us = now_us

        # Smooth easing of displayed telemetry
        self._display_rpm += (self._rpm - self._display_rpm) * min(1.0, dt * 8.0)
        self._display_percent += (self._percent - self._display_percent) * min(1.0, dt * 8.0)

        # Visually pleasing turbine angular velocity proportional to RPM (scaled so blades look fluid)
        if self._display_rpm > 50 or self._display_percent > 2:
            norm_speed = max(self._display_percent / 100.0, min(1.0, self._display_rpm / 5000.0))
            rad_per_sec = 0.9 + norm_speed * 6.8
            self._angle = (self._angle + rad_per_sec * dt) % (2.0 * math.pi)

        self.queue_draw()
        return True

    def _on_draw(self, _area: Gtk.DrawingArea, cr: cairo.Context, width: int, height: int) -> None:
        cx = width / 2.0
        cy = height / 2.0
        radius = min(width, height) * 0.45

        cr.set_antialias(cairo.ANTIALIAS_BEST)

        # Accent color adapts smoothly to load / emergency
        if self._emergency:
            accent_start = (1.0, 0.27, 0.23)  # Apple Red
            accent_end = (1.0, 0.48, 0.35)
        elif self._display_percent >= 82.0:
            accent_start = (1.0, 0.62, 0.04)  # Apple Amber
            accent_end = (1.0, 0.80, 0.22)
        else:
            accent_start = (0.04, 0.52, 1.0)  # Apple Blue #0A84FF
            accent_end = (0.35, 0.78, 0.98)   # Apple Cyan #5AC8FA

        # Subtle outer machined bezel ring
        bezel_grad = cairo.LinearGradient(cx - radius, cy - radius, cx + radius, cy + radius)
        if self._dark:
            bezel_grad.add_color_stop_rgb(0.0, 0.25, 0.26, 0.30)
            bezel_grad.add_color_stop_rgb(0.5, 0.16, 0.17, 0.20)
            bezel_grad.add_color_stop_rgb(1.0, 0.10, 0.11, 0.14)
        else:
            bezel_grad.add_color_stop_rgb(0.0, 0.98, 0.98, 1.0)
            bezel_grad.add_color_stop_rgb(0.5, 0.90, 0.91, 0.94)
            bezel_grad.add_color_stop_rgb(1.0, 0.81, 0.83, 0.88)

        cr.arc(cx, cy, radius, 0, 2 * math.pi)
        cr.set_source(bezel_grad)
        cr.fill()

        # Progress ring track
        ring_r = radius * 0.89
        ring_w = max(6.5, radius * 0.088)
        cr.set_line_width(ring_w)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        if self._dark:
            cr.set_source_rgba(1.0, 1.0, 1.0, 0.08)
        else:
            cr.set_source_rgba(0.0, 0.0, 0.0, 0.08)
        cr.arc(cx, cy, ring_r, 0, 2 * math.pi)
        cr.stroke()

        # Active luminous progress arc (starts at 12 o'clock)
        frac = max(0.015, self._display_percent / 100.0)
        start_a = -math.pi / 2.0
        end_a = start_a + frac * 2.0 * math.pi

        arc_grad = cairo.LinearGradient(cx - ring_r, cy - ring_r, cx + ring_r, cy + ring_r)
        arc_grad.add_color_stop_rgb(0.0, *accent_start)
        arc_grad.add_color_stop_rgb(1.0, *accent_end)

        # Soft halo under active arc
        cr.save()
        cr.set_line_width(ring_w * 1.9)
        cr.set_source_rgba(accent_start[0], accent_start[1], accent_start[2], 0.18 if self._dark else 0.14)
        cr.arc(cx, cy, ring_r, start_a, end_a)
        cr.stroke()
        cr.restore()

        cr.set_line_width(ring_w)
        cr.set_source(arc_grad)
        cr.arc(cx, cy, ring_r, start_a, end_a)
        cr.stroke()

        # Recessed sapphire chamber
        chamber_r = radius * 0.77
        cav = cairo.RadialGradient(cx, cy - chamber_r * 0.15, chamber_r * 0.08, cx, cy, chamber_r)
        if self._dark:
            cav.add_color_stop_rgb(0.0, 0.11, 0.14, 0.21)
            cav.add_color_stop_rgb(0.7, 0.06, 0.08, 0.12)
            cav.add_color_stop_rgb(1.0, 0.03, 0.04, 0.07)
        else:
            cav.add_color_stop_rgb(0.0, 0.16, 0.20, 0.28)
            cav.add_color_stop_rgb(0.75, 0.09, 0.11, 0.17)
            cav.add_color_stop_rgb(1.0, 0.05, 0.06, 0.10)

        cr.arc(cx, cy, chamber_r, 0, 2 * math.pi)
        cr.set_source(cav)
        cr.fill()

        # Clip to chamber and draw rotating 9-blade metallic turbine
        cr.save()
        cr.arc(cx, cy, chamber_r - 1.5, 0, 2 * math.pi)
        cr.clip()

        cr.translate(cx, cy)
        cr.rotate(self._angle)

        blade_count = 9
        scale = chamber_r / 290.0
        for i in range(blade_count):
            cr.save()
            cr.rotate(i * (2.0 * math.pi / blade_count))
            cr.scale(scale, scale)

            # Swept aerodynamic blade shape matching our Apple icon
            cr.move_to(-14, -44)
            cr.curve_to(-46, -102, -62, -176, -36, -244)
            cr.curve_to(-24, -257, 18, -260, 44, -248)
            cr.curve_to(58, -240, 62, -220, 50, -196)
            cr.curve_to(32, -158, 26, -102, 22, -44)
            cr.close_path()

            bgrad = cairo.LinearGradient(-45, -250, 55, -50)
            bgrad.add_color_stop_rgb(0.0, 0.44, 0.48, 0.56)
            bgrad.add_color_stop_rgb(0.45, 0.27, 0.31, 0.38)
            bgrad.add_color_stop_rgb(1.0, 0.13, 0.15, 0.20)
            cr.set_source(bgrad)
            cr.fill_preserve()

            cr.set_source_rgba(0.65, 0.85, 1.0, 0.18)
            cr.set_line_width(3.0)
            cr.stroke()
            cr.restore()

        cr.restore()

        # Inner recessed chamber shadow ring
        cr.arc(cx, cy, chamber_r, 0, 2 * math.pi)
        cr.set_source_rgba(0.0, 0.0, 0.0, 0.45)
        cr.set_line_width(3.0)
        cr.stroke()

        # Subtle sapphire glass reflection at top of chamber
        cr.save()
        cr.arc(cx, cy, chamber_r - 1, 0, 2 * math.pi)
        cr.clip()
        glass = cairo.LinearGradient(cx, cy - chamber_r, cx, cy + chamber_r * 0.1)
        glass.add_color_stop_rgba(0.0, 1.0, 1.0, 1.0, 0.22)
        glass.add_color_stop_rgba(0.5, 1.0, 1.0, 1.0, 0.04)
        glass.add_color_stop_rgba(1.0, 1.0, 1.0, 1.0, 0.0)
        cr.save()
        cr.translate(cx, cy - chamber_r * 0.55)
        cr.scale(1.1, 0.58)
        cr.arc(0, 0, chamber_r * 0.82, 0, 2 * math.pi)
        cr.restore()
        cr.set_source(glass)
        cr.fill()
        cr.restore()

        # Machined aluminum central hub with live percentage text
        hub_r = chamber_r * 0.38
        hub_g = cairo.RadialGradient(cx - hub_r * 0.28, cy - hub_r * 0.28, hub_r * 0.1, cx, cy, hub_r)
        hub_g.add_color_stop_rgb(0.0, 0.96, 0.97, 1.0)
        hub_g.add_color_stop_rgb(0.6, 0.78, 0.81, 0.87)
        hub_g.add_color_stop_rgb(1.0, 0.45, 0.49, 0.56)
        cr.arc(cx, cy, hub_r, 0, 2 * math.pi)
        cr.set_source(hub_g)
        cr.fill()

        core_r = hub_r * 0.80
        core_g = cairo.RadialGradient(cx - core_r * 0.25, cy - core_r * 0.3, core_r * 0.08, cx, cy, core_r)
        core_g.add_color_stop_rgb(0.0, accent_end[0], accent_end[1], accent_end[2])
        core_g.add_color_stop_rgb(0.75, accent_start[0], accent_start[1], accent_start[2])
        core_g.add_color_stop_rgb(1.0, accent_start[0] * 0.55, accent_start[1] * 0.55, accent_start[2] * 0.7)
        cr.arc(cx, cy, core_r, 0, 2 * math.pi)
        cr.set_source(core_g)
        cr.fill()

        # Crisp percentage label inside center hub
        pct_text = f"{int(round(self._display_percent))}%"
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        cr.set_font_size(max(11.0, core_r * 0.68))
        ext = cr.text_extents(pct_text)
        cr.set_source_rgba(1.0, 1.0, 1.0, 0.97)
        cr.move_to(cx - ext.width / 2.0 - ext.x_bearing, cy - ext.height / 2.0 - ext.y_bearing)
        cr.show_text(pct_text)


class FanCurveEditorWidget(Gtk.DrawingArea):
    """Apple Stocks / Health inspired interactive draggable thermal fan curve graph."""

    TEMP_MIN = 25.0
    TEMP_MAX = 95.0

    def __init__(
        self,
        points: List[CurvePoint],
        on_change: Optional[Callable[[List[CurvePoint]], None]] = None,
    ) -> None:
        super().__init__()
        self.set_content_height(226)
        self.set_hexpand(True)
        self.set_draw_func(self._on_draw)

        self._points: List[CurvePoint] = sorted(list(points), key=lambda p: p[0])
        self._on_change = on_change
        self._current_temp: float = 48.0
        self._emergency_temp: float = 88.0
        self._dark: bool = True
        self._curve_active: bool = False

        self._dragging_idx: Optional[int] = None
        self._hover_idx: Optional[int] = None

        # Pointer motion & drag gestures (GTK4 native)
        drag = Gtk.GestureDrag.new()
        drag.connect("drag-begin", self._on_drag_begin)
        drag.connect("drag-update", self._on_drag_update)
        drag.connect("drag-end", self._on_drag_end)
        self.add_controller(drag)

        motion = Gtk.EventControllerMotion.new()
        motion.connect("motion", self._on_motion)
        motion.connect("leave", self._on_leave)
        self.add_controller(motion)

    def set_theme(self, dark: bool) -> None:
        self._dark = dark
        self.queue_draw()

    def set_points(self, points: List[CurvePoint]) -> None:
        self._points = sorted([(float(t), float(p)) for t, p in points], key=lambda item: item[0])
        self.queue_draw()

    def get_points(self) -> List[CurvePoint]:
        return list(self._points)

    def set_live_state(self, current_temp: float, emergency_temp: float, active: bool) -> None:
        self._current_temp = float(current_temp)
        self._emergency_temp = float(emergency_temp)
        self._curve_active = active
        self.queue_draw()

    def _plot_rect(self, width: float, height: float) -> Tuple[float, float, float, float]:
        left, right, top, bottom = 44.0, 18.0, 18.0, 30.0
        return left, top, max(40.0, width - left - right), max(40.0, height - top - bottom)

    def _to_canvas(self, temp: float, duty: float, rect: Tuple[float, float, float, float]) -> Tuple[float, float]:
        x0, y0, pw, ph = rect
        tx = (temp - self.TEMP_MIN) / (self.TEMP_MAX - self.TEMP_MIN)
        ty = 1.0 - (duty / 100.0)
        return x0 + max(0.0, min(1.0, tx)) * pw, y0 + max(0.0, min(1.0, ty)) * ph

    def _from_canvas(self, x: float, y: float, rect: Tuple[float, float, float, float]) -> Tuple[float, float]:
        x0, y0, pw, ph = rect
        tx = max(0.0, min(1.0, (x - x0) / pw))
        ty = max(0.0, min(1.0, 1.0 - (y - y0) / ph))
        temp = self.TEMP_MIN + tx * (self.TEMP_MAX - self.TEMP_MIN)
        duty = ty * 100.0
        return round(temp, 1), round(duty, 1)

    def _hit_test(self, x: float, y: float) -> Optional[int]:
        rect = self._plot_rect(self.get_width(), self.get_height())
        best_idx = None
        best_dist = 18.0
        for idx, (t, d) in enumerate(self._points):
            px, py = self._to_canvas(t, d, rect)
            dist = math.hypot(x - px, y - py)
            if dist < best_dist:
                best_dist = dist
                best_idx = idx
        return best_idx

    def _on_motion(self, _ctrl: Gtk.EventControllerMotion, x: float, y: float) -> None:
        if self._dragging_idx is not None:
            return
        hit = self._hit_test(x, y)
        if hit != self._hover_idx:
            self._hover_idx = hit
            self.set_cursor_from_name("grab" if hit is not None else "default")
            self.queue_draw()

    def _on_leave(self, _ctrl: Gtk.EventControllerMotion) -> None:
        if self._dragging_idx is None:
            self._hover_idx = None
            self.set_cursor_from_name("default")
            self.queue_draw()

    def _on_drag_begin(self, _gesture: Gtk.GestureDrag, start_x: float, start_y: float) -> None:
        hit = self._hit_test(start_x, start_y)
        self._dragging_idx = hit
        if hit is not None:
            self._drag_origin = (start_x, start_y)
            self.set_cursor_from_name("grabbing")
            self.queue_draw()

    def _on_drag_update(self, _gesture: Gtk.GestureDrag, offset_x: float, offset_y: float) -> None:
        if self._dragging_idx is None:
            return
        idx = self._dragging_idx
        rect = self._plot_rect(self.get_width(), self.get_height())
        ox, oy = self._drag_origin
        new_t, new_d = self._from_canvas(ox + offset_x, oy + offset_y, rect)

        # Keep points ordered cleanly with >= 3°C spacing from neighbors
        min_t = self.TEMP_MIN if idx == 0 else self._points[idx - 1][0] + 3.0
        max_t = self.TEMP_MAX if idx == len(self._points) - 1 else self._points[idx + 1][0] - 3.0
        new_t = round(max(min_t, min(max_t, new_t)), 1)
        new_d = round(max(0.0, min(100.0, new_d)), 0)

        self._points[idx] = (new_t, new_d)
        self.queue_draw()

    def _on_drag_end(self, _gesture: Gtk.GestureDrag, _ox: float, _oy: float) -> None:
        if self._dragging_idx is not None:
            self._dragging_idx = None
            self.set_cursor_from_name("default")
            self.queue_draw()
            if self._on_change:
                self._on_change(list(self._points))

    def _on_draw(self, _area: Gtk.DrawingArea, cr: cairo.Context, width: int, height: int) -> None:
        cr.set_antialias(cairo.ANTIALIAS_BEST)
        rect = self._plot_rect(float(width), float(height))
        x0, y0, pw, ph = rect

        # Soft rounded chart backdrop
        _set_rounded_rect(cr, x0, y0, pw, ph, 12.0)
        if self._dark:
            cr.set_source_rgba(0.07, 0.07, 0.09, 0.85)
        else:
            cr.set_source_rgba(0.95, 0.96, 0.98, 0.95)
        cr.fill()

        # Subtle thermal emergency zone shading on right side (>= emergency_temp)
        em_x, _ = self._to_canvas(self._emergency_temp, 0.0, rect)
        if em_x < x0 + pw:
            cr.save()
            _set_rounded_rect(cr, x0, y0, pw, ph, 12.0)
            cr.clip()
            cr.rectangle(em_x, y0, (x0 + pw) - em_x, ph)
            cr.set_source_rgba(1.0, 0.27, 0.23, 0.11 if self._dark else 0.08)
            cr.fill()
            cr.move_to(em_x, y0)
            cr.line_to(em_x, y0 + ph)
            cr.set_source_rgba(1.0, 0.27, 0.23, 0.35)
            cr.set_line_width(1.0)
            cr.set_dash([4.0, 4.0])
            cr.stroke()
            cr.set_dash([])
            cr.restore()

        # Horizontal & vertical subtle gridlines
        cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_NORMAL)
        cr.set_font_size(10.5)

        for pct in (0, 25, 50, 75, 100):
            _, gy = self._to_canvas(self.TEMP_MIN, float(pct), rect)
            if 0 < pct < 100:
                cr.move_to(x0 + 1, gy)
                cr.line_to(x0 + pw - 1, gy)
                cr.set_source_rgba(1.0, 1.0, 1.0, 0.065) if self._dark else cr.set_source_rgba(0.0, 0.0, 0.0, 0.065)
                cr.set_line_width(1.0)
                cr.set_dash([3.0, 4.0])
                cr.stroke()
                cr.set_dash([])

            lbl = f"{pct}%"
            ext = cr.text_extents(lbl)
            cr.set_source_rgba(0.92, 0.92, 0.95, 0.45) if self._dark else cr.set_source_rgba(0.15, 0.15, 0.18, 0.50)
            cr.move_to(x0 - ext.width - 8, gy + ext.height / 2.0)
            cr.show_text(lbl)

        for temp in (30, 45, 60, 75, 90):
            gx, _ = self._to_canvas(float(temp), 0.0, rect)
            cr.move_to(gx, y0 + 1)
            cr.line_to(gx, y0 + ph - 1)
            cr.set_source_rgba(1.0, 1.0, 1.0, 0.05) if self._dark else cr.set_source_rgba(0.0, 0.0, 0.0, 0.05)
            cr.set_line_width(1.0)
            cr.stroke()

            lbl = f"{temp}°"
            ext = cr.text_extents(lbl)
            cr.set_source_rgba(0.92, 0.92, 0.95, 0.45) if self._dark else cr.set_source_rgba(0.15, 0.15, 0.18, 0.50)
            cr.move_to(gx - ext.width / 2.0, y0 + ph + 18)
            cr.show_text(lbl)

        # Curve coordinates including flat extensions to edges
        if self._points:
            ordered = sorted(self._points, key=lambda p: p[0])
            poly: List[Tuple[float, float]] = [self._to_canvas(self.TEMP_MIN, ordered[0][1], rect)]
            for t, d in ordered:
                poly.append(self._to_canvas(t, d, rect))
            poly.append(self._to_canvas(self.TEMP_MAX, ordered[-1][1], rect))

            # Gradient area fill under curve
            cr.save()
            _set_rounded_rect(cr, x0, y0, pw, ph, 12.0)
            cr.clip()

            cr.move_to(poly[0][0], y0 + ph)
            for px, py in poly:
                cr.line_to(px, py)
            cr.line_to(poly[-1][0], y0 + ph)
            cr.close_path()

            fill_grad = cairo.LinearGradient(0, y0, 0, y0 + ph)
            alpha_top = 0.34 if self._curve_active else 0.18
            fill_grad.add_color_stop_rgba(0.0, 0.04, 0.52, 1.0, alpha_top)
            fill_grad.add_color_stop_rgba(0.75, 0.35, 0.78, 0.98, 0.06)
            fill_grad.add_color_stop_rgba(1.0, 0.04, 0.52, 1.0, 0.0)
            cr.set_source(fill_grad)
            cr.fill()

            # Curve stroke
            cr.move_to(poly[0][0], poly[0][1])
            for px, py in poly[1:]:
                cr.line_to(px, py)
            line_grad = cairo.LinearGradient(x0, 0, x0 + pw, 0)
            line_grad.add_color_stop_rgb(0.0, 0.35, 0.78, 0.98)
            line_grad.add_color_stop_rgb(0.65, 0.04, 0.52, 1.0)
            line_grad.add_color_stop_rgb(1.0, 1.0, 0.62, 0.04)
            cr.set_source(line_grad)
            cr.set_line_width(3.0 if self._curve_active else 2.4)
            cr.set_line_join(cairo.LINE_JOIN_ROUND)
            cr.set_line_cap(cairo.LINE_CAP_ROUND)
            cr.stroke()
            cr.restore()

            # Live current temperature crosshair & glowing indicator dot
            clamped_t = max(self.TEMP_MIN, min(self.TEMP_MAX, self._current_temp))
            live_duty = evaluate_curve(ordered, self._current_temp)
            lx, ly = self._to_canvas(clamped_t, live_duty, rect)

            cr.move_to(lx, y0 + 2)
            cr.line_to(lx, y0 + ph - 2)
            cr.set_source_rgba(0.19, 0.82, 0.35, 0.38)
            cr.set_line_width(1.2)
            cr.set_dash([3.0, 3.0])
            cr.stroke()
            cr.set_dash([])

            # Outer pulse halo
            cr.arc(lx, ly, 10.5, 0, 2 * math.pi)
            cr.set_source_rgba(0.19, 0.82, 0.35, 0.24)
            cr.fill()
            cr.arc(lx, ly, 5.2, 0, 2 * math.pi)
            cr.set_source_rgb(0.19, 0.82, 0.35)
            cr.fill()
            cr.arc(lx, ly, 5.2, 0, 2 * math.pi)
            cr.set_source_rgba(1.0, 1.0, 1.0, 0.92)
            cr.set_line_width(1.6)
            cr.stroke()

            # Draggable Apple-style control points
            for idx, (t, d) in enumerate(ordered):
                px, py = self._to_canvas(t, d, rect)
                is_active = idx == self._dragging_idx or idx == self._hover_idx
                if is_active:
                    cr.arc(px, py, 13.0, 0, 2 * math.pi)
                    cr.set_source_rgba(0.04, 0.52, 1.0, 0.24)
                    cr.fill()

                r = 6.8 if is_active else 5.5
                cr.arc(px, py, r, 0, 2 * math.pi)
                cr.set_source_rgb(1.0, 1.0, 1.0)
                cr.fill()

                cr.arc(px, py, r, 0, 2 * math.pi)
                cr.set_source_rgb(0.04, 0.52, 1.0)
                cr.set_line_width(2.6)
                cr.stroke()

                # Floating Apple pill tooltip on drag/hover
                if is_active:
                    tip = f"{int(round(t))}°C · {int(round(d))}%"
                    cr.select_font_face("Sans", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
                    cr.set_font_size(11.0)
                    ext = cr.text_extents(tip)
                    bw = ext.width + 16
                    bh = 23
                    bx = max(x0 + 4, min(x0 + pw - bw - 4, px - bw / 2.0))
                    by = py - bh - 12 if py - bh - 12 > y0 + 2 else py + 14

                    _set_rounded_rect(cr, bx, by, bw, bh, 8.0)
                    if self._dark:
                        cr.set_source_rgba(0.16, 0.16, 0.20, 0.95)
                    else:
                        cr.set_source_rgba(0.12, 0.12, 0.15, 0.92)
                    cr.fill()

                    cr.set_source_rgb(1.0, 1.0, 1.0)
                    cr.move_to(bx + 8, by + 15.5)
                    cr.show_text(tip)

        # Hairline frame border
        _set_rounded_rect(cr, x0, y0, pw, ph, 12.0)
        cr.set_source_rgba(1.0, 1.0, 1.0, 0.08) if self._dark else cr.set_source_rgba(0.0, 0.0, 0.0, 0.08)
        cr.set_line_width(1.0)
        cr.stroke()


class SparklineWidget(Gtk.DrawingArea):
    """Minimal Apple Health-style real-time temperature sparkline."""

    def __init__(self, max_points: int = 45) -> None:
        super().__init__()
        self.set_content_height(38)
        self.set_hexpand(True)
        self.set_draw_func(self._on_draw)
        self._values: Deque[float] = deque(maxlen=max_points)
        self._dark: bool = True

    def set_theme(self, dark: bool) -> None:
        self._dark = dark
        self.queue_draw()

    def push_value(self, temp_c: float) -> None:
        self._values.append(float(temp_c))
        self.queue_draw()

    def _on_draw(self, _area: Gtk.DrawingArea, cr: cairo.Context, width: int, height: int) -> None:
        if len(self._values) < 2:
            return
        cr.set_antialias(cairo.ANTIALIAS_BEST)
        vals = list(self._values)
        latest = vals[-1]

        if latest >= 80.0:
            col = (1.0, 0.27, 0.23)  # Apple Red
        elif latest >= 64.0:
            col = (1.0, 0.62, 0.04)  # Apple Orange
        else:
            col = (0.19, 0.82, 0.35) if self._dark else (0.20, 0.78, 0.35)  # Apple Green

        vmin = min(min(vals) - 4.0, 30.0)
        vmax = max(max(vals) + 4.0, vmin + 15.0)
        pad_y = 4.0
        usable_h = max(10.0, height - pad_y * 2.0)
        step_x = width / max(1, len(vals) - 1)

        pts = [
            (i * step_x, pad_y + (1.0 - (v - vmin) / (vmax - vmin)) * usable_h)
            for i, v in enumerate(vals)
        ]

        # Soft area gradient
        cr.move_to(pts[0][0], height)
        for px, py in pts:
            cr.line_to(px, py)
        cr.line_to(pts[-1][0], height)
        cr.close_path()

        grad = cairo.LinearGradient(0, 0, 0, height)
        grad.add_color_stop_rgba(0.0, col[0], col[1], col[2], 0.28)
        grad.add_color_stop_rgba(1.0, col[0], col[1], col[2], 0.0)
        cr.set_source(grad)
        cr.fill()

        # Crisp line
        cr.move_to(pts[0][0], pts[0][1])
        for px, py in pts[1:]:
            cr.line_to(px, py)
        cr.set_source_rgb(*col)
        cr.set_line_width(2.0)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        cr.set_line_cap(cairo.LINE_CAP_ROUND)
        cr.stroke()

        # Endpoint highlight dot
        lx, ly = pts[-1]
        cr.arc(lx, ly, 3.0, 0, 2 * math.pi)
        cr.set_source_rgb(*col)
        cr.fill()

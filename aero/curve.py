"""Thermal fan curve evaluation with hysteresis, acoustic smoothing, and emergency override."""

from __future__ import annotations

from typing import List, Optional, Tuple

CurvePoint = Tuple[float, float]


def evaluate_curve(points: List[CurvePoint], temp_c: float) -> float:
    """Piecewise linear interpolation of fan duty (%) for a given temperature (°C)."""
    if not points:
        return 50.0
    ordered = sorted(points, key=lambda p: p[0])
    if temp_c <= ordered[0][0]:
        return max(0.0, min(100.0, ordered[0][1]))
    if temp_c >= ordered[-1][0]:
        return max(0.0, min(100.0, ordered[-1][1]))

    for (t0, d0), (t1, d1) in zip(ordered, ordered[1:]):
        if t0 <= temp_c <= t1:
            if abs(t1 - t0) < 1e-6:
                return max(0.0, min(100.0, d1))
            ratio = (temp_c - t0) / (t1 - t0)
            duty = d0 + ratio * (d1 - d0)
            return max(0.0, min(100.0, duty))
    return max(0.0, min(100.0, ordered[-1][1]))


class CurveController:
    """Computes acoustically smooth target fan duty with hysteresis and thermal safety."""

    def __init__(
        self,
        hysteresis_c: float = 3.0,
        emergency_temp_c: float = 88.0,
        max_step_up: float = 12.0,
        max_step_down: float = 5.0,
    ) -> None:
        self.hysteresis_c = max(0.5, float(hysteresis_c))
        self.emergency_temp_c = max(70.0, float(emergency_temp_c))
        self.max_step_up = max_step_up
        self.max_step_down = max_step_down
        self._effective_temp: Optional[float] = None
        self._last_duty: Optional[float] = None
        self.emergency_active: bool = False

    def reset(self) -> None:
        self._effective_temp = None
        self._last_duty = None
        self.emergency_active = False

    def step(self, points: List[CurvePoint], current_temp_c: float) -> float:
        """Compute next duty percentage (0..100) applying hysteresis and acoustic damping."""
        if current_temp_c >= self.emergency_temp_c:
            self.emergency_active = True
            self._effective_temp = current_temp_c
            self._last_duty = 100.0
            return 100.0

        # Release emergency only after dropping below emergency_temp - hysteresis
        if self.emergency_active:
            if current_temp_c <= self.emergency_temp_c - self.hysteresis_c:
                self.emergency_active = False
            else:
                self._last_duty = 100.0
                return 100.0

        if self._effective_temp is None:
            self._effective_temp = current_temp_c
        else:
            # Always respond immediately when temperature rises; require hysteresis drop to ramp down
            if current_temp_c > self._effective_temp:
                self._effective_temp = current_temp_c
            elif current_temp_c <= self._effective_temp - self.hysteresis_c:
                self._effective_temp = current_temp_c

        raw_target = evaluate_curve(points, self._effective_temp)

        if self._last_duty is None:
            self._last_duty = raw_target
            return round(raw_target, 1)

        delta = raw_target - self._last_duty
        if delta > self.max_step_up:
            next_duty = self._last_duty + self.max_step_up
        elif delta < -self.max_step_down:
            next_duty = self._last_duty - self.max_step_down
        else:
            next_duty = raw_target

        self._last_duty = max(0.0, min(100.0, next_duty))
        return round(self._last_duty, 1)

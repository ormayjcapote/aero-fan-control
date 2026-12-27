"""Persistent configuration and curve presets for Aero."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Dict, List, Tuple

from aero.i18n import detect_system_language

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "aero-fan-control"
CONFIG_PATH = CONFIG_DIR / "config.json"

CurvePoint = Tuple[float, float]  # (temp_c, duty_percent)

CURVE_PRESETS: Dict[str, List[CurvePoint]] = {
    "quiet": [
        (35.0, 20.0),
        (50.0, 28.0),
        (65.0, 45.0),
        (78.0, 72.0),
        (88.0, 100.0),
    ],
    "balanced": [
        (35.0, 25.0),
        (48.0, 38.0),
        (62.0, 58.0),
        (75.0, 82.0),
        (85.0, 100.0),
    ],
    "performance": [
        (35.0, 38.0),
        (48.0, 55.0),
        (60.0, 75.0),
        (72.0, 92.0),
        (80.0, 100.0),
    ],
}


@dataclass
class AeroConfig:
    theme: str = "dark"  # "dark" | "light"
    language: str = field(default_factory=detect_system_language)  # "es" | "en"
    active_profile: str = "auto"  # "auto" | "silent" | "balanced" | "performance" | "max" | "manual" | "curve"
    manual_percent: int = 55
    curve_enabled: bool = False
    curve_sensor_id: str = ""
    hysteresis_c: float = 3.0
    emergency_temp_c: float = 88.0
    restore_auto_on_exit: bool = True
    poll_interval_ms: int = 1200
    demo_mode: bool = False
    curve_points: List[List[float]] = field(
        default_factory=lambda: [[t, p] for t, p in CURVE_PRESETS["balanced"]]
    )

    def get_curve_tuples(self) -> List[CurvePoint]:
        pts = [(float(p[0]), float(p[1])) for p in self.curve_points if len(p) == 2]
        pts.sort(key=lambda item: item[0])
        return pts or list(CURVE_PRESETS["balanced"])

    def set_curve_tuples(self, points: List[CurvePoint]) -> None:
        cleaned = sorted(
            [(round(max(25.0, min(100.0, float(t))), 1), round(max(0.0, min(100.0, float(p))), 1)) for t, p in points],
            key=lambda item: item[0],
        )
        self.curve_points = [[t, p] for t, p in cleaned]

    def save(self, path: Path = CONFIG_PATH) -> bool:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            tmp = path.with_suffix(".tmp")
            tmp.write_text(json.dumps(asdict(self), indent=2, ensure_ascii=False), encoding="utf-8")
            tmp.replace(path)
            return True
        except OSError:
            return False

    @classmethod
    def load(cls, path: Path = CONFIG_PATH) -> "AeroConfig":
        if not path.exists():
            return cls()
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            valid_fields = {f.name for f in cls.__dataclass_fields__.values()}  # type: ignore[attr-defined]
            filtered = {k: v for k, v in raw.items() if k in valid_fields}
            return cls(**filtered)
        except Exception:
            return cls()

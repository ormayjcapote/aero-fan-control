"""Universal Linux hwmon, ACPI platform-profile, and vendor laptop fan controller for CachyOS."""

from __future__ import annotations

import math
import os
import platform
import random
import re
import shutil
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from aero.i18n import tr

HWMON_ROOT = Path("/sys/class/hwmon")
ASUS_POLICY_PATH = Path("/sys/devices/platform/asus-nb-wmi/throttle_thermal_policy")
ACPI_PROFILE_PATH = Path("/sys/firmware/acpi/platform_profile")
ACPI_CHOICES_PATH = Path("/sys/firmware/acpi/platform_profile_choices")
HELPER_PKG_PATH = Path("/usr/lib/aero-fan-control/aero-helper")
HELPER_INSTALLED_PATH = Path("/usr/local/libexec/aero-helper")
HELPER_LOCAL_PATH = Path(__file__).resolve().parent.parent / "scripts" / "aero-helper"


@dataclass
class FanInfo:
    id: str
    name: str
    chip: str
    rpm: int
    max_rpm: int
    percent: float
    mode: str  # "auto" | "manual" | "max" | "profile"
    supports_pwm: bool
    supports_boost: bool
    hwmon_dir: Optional[str] = None
    pwm_path: Optional[str] = None
    pwm_enable_path: Optional[str] = None


@dataclass
class TempSensor:
    id: str
    label: str
    chip: str
    temp_c: float
    crit_c: Optional[float] = None
    max_c: Optional[float] = None
    category: str = "system"  # "cpu" | "gpu" | "nvme" | "system"


@dataclass
class PlatformThermal:
    backend: str  # "asus-nb-wmi" | "acpi" | "none"
    current_profile: str  # "silent" | "balanced" | "performance" | "unknown"
    available_profiles: List[str] = field(default_factory=list)
    control_path: Optional[str] = None


@dataclass
class TelemetrySnapshot:
    timestamp: float
    fans: List[FanInfo]
    temps: List[TempSensor]
    platform_thermal: PlatformThermal
    kernel_release: str
    distro_name: str
    is_demo: bool = False


def _read_text(path: Path) -> Optional[str]:
    try:
        return path.read_text(encoding="utf-8", errors="ignore").strip()
    except OSError:
        return None


def _read_int(path: Path) -> Optional[int]:
    txt = _read_text(path)
    if txt is None:
        return None
    try:
        return int(txt)
    except ValueError:
        return None


def detect_distro_name() -> str:
    os_release = Path("/etc/os-release")
    txt = _read_text(os_release)
    if txt:
        for line in txt.splitlines():
            if line.startswith("PRETTY_NAME="):
                return line.split("=", 1)[1].strip().strip('"')
    return "CachyOS Linux"


def _friendly_fan_name(raw_label: str, chip: str, index: int, lang: str = "es") -> str:
    low = (raw_label or "").lower()
    if "cpu" in low:
        return tr(lang, "fan_cpu")
    if "gpu" in low or chip in ("amdgpu", "nouveau", "nvidia"):
        return tr(lang, "fan_gpu")
    if "mid" in low:
        return tr(lang, "fan_aux")
    if "pump" in low or "aio" in low:
        return tr(lang, "fan_pump")
    if "cha" in low or "sys" in low or "case" in low:
        return tr(lang, "fan_chassis", index=index)
    if raw_label:
        return raw_label.replace("_", " ").title()
    return tr(lang, "fan_generic", index=index, chip=chip)


def _classify_sensor(chip: str, label: str, lang: str = "es") -> Tuple[str, str]:
    chip_l = chip.lower()
    lbl_l = label.lower()
    if chip_l in ("coretemp", "k10temp", "zenpower", "fam15h_power"):
        if "package" in lbl_l or "tctl" in lbl_l or "tdie" in lbl_l:
            return tr(lang, "sensor_cpu_pkg"), "cpu"
        return label, "cpu"
    if chip_l in ("amdgpu", "nouveau", "radeon", "nvidia"):
        if "junction" in lbl_l or "hotspot" in lbl_l:
            return tr(lang, "sensor_gpu_hotspot"), "gpu"
        if "edge" in lbl_l or not label:
            return tr(lang, "sensor_gpu_core"), "gpu"
        return f"GPU {label}", "gpu"
    if "nvme" in chip_l or "drivetemp" in chip_l:
        return tr(lang, "sensor_nvme") if "composite" in lbl_l or not label else f"SSD {label}", "nvme"
    if chip_l == "acpitz":
        return tr(lang, "sensor_acpi"), "system"
    if chip_l in ("iwlwifi_1", "mt7921", "ath11k"):
        return tr(lang, "sensor_wifi"), "system"
    return label or chip.upper(), "system"


class LinuxHardwareBackend:
    """Reads live telemetry from Linux sysfs hwmon/ACPI and applies fan/profile changes safely."""

    def __init__(self, hwmon_root: Path = HWMON_ROOT) -> None:
        self.hwmon_root = hwmon_root
        self._max_rpm_memory: Dict[str, int] = {}
        self._kernel = platform.release()
        self._distro = detect_distro_name()

    def _detect_platform_thermal(self) -> PlatformThermal:
        if ASUS_POLICY_PATH.exists():
            val = _read_int(ASUS_POLICY_PATH)
            mapping = {0: "balanced", 1: "performance", 2: "silent"}
            return PlatformThermal(
                backend="asus-nb-wmi",
                current_profile=mapping.get(val, "balanced"),
                available_profiles=["silent", "balanced", "performance"],
                control_path=str(ASUS_POLICY_PATH),
            )
        if ACPI_PROFILE_PATH.exists():
            cur = _read_text(ACPI_PROFILE_PATH) or "balanced"
            choices_txt = _read_text(ACPI_CHOICES_PATH) or ""
            choices = [c for c in choices_txt.split() if c]
            norm_map = {"low-power": "silent", "quiet": "silent", "balanced": "balanced", "performance": "performance"}
            avail = []
            for c in choices:
                mapped = norm_map.get(c)
                if mapped and mapped not in avail:
                    avail.append(mapped)
            return PlatformThermal(
                backend="acpi",
                current_profile=norm_map.get(cur, "balanced"),
                available_profiles=avail or ["balanced"],
                control_path=str(ACPI_PROFILE_PATH),
            )
        return PlatformThermal(backend="none", current_profile="unknown", available_profiles=[])

    def read_snapshot(self, lang: str = "es") -> TelemetrySnapshot:
        fans: List[FanInfo] = []
        temps: List[TempSensor] = []
        core_temps: List[float] = []
        core_crit: Optional[float] = None
        core_max: Optional[float] = None

        if self.hwmon_root.exists():
            hwmon_dirs = sorted(self.hwmon_root.glob("hwmon*"), key=lambda p: int(re.sub(r"\D", "", p.name) or 0))
            for hdir in hwmon_dirs:
                chip = _read_text(hdir / "name") or hdir.name

                # Discover fans in this hwmon
                fan_inputs = sorted(hdir.glob("fan*_input"))
                seen_pwm_indices = set()
                for fpath in fan_inputs:
                    m = re.match(r"fan(\d+)_input$", fpath.name)
                    if not m:
                        continue
                    idx = int(m.group(1))
                    seen_pwm_indices.add(idx)
                    rpm = _read_int(fpath)
                    if rpm is None:
                        rpm = 0
                    raw_label = _read_text(hdir / f"fan{idx}_label") or ""
                    fan_id = f"{hdir.name}:fan{idx}"

                    # Estimate or read max RPM
                    hw_max = _read_int(hdir / f"fan{idx}_max")
                    prev_max = self._max_rpm_memory.get(fan_id, 5200 if "asus" in chip.lower() else 3600)
                    max_rpm = max(hw_max or 0, prev_max, rpm, 2400)
                    self._max_rpm_memory[fan_id] = max_rpm

                    pwm_file = hdir / f"pwm{idx}"
                    pwm_enable_file = hdir / f"pwm{idx}_enable"
                    supports_pwm = pwm_file.exists()
                    supports_boost = pwm_enable_file.exists()

                    pwm_enable = _read_int(pwm_enable_file) if supports_boost else None
                    pwm_val = _read_int(pwm_file) if supports_pwm else None

                    if pwm_val is not None:
                        pct = round((pwm_val / 255.0) * 100.0, 1)
                    elif pwm_enable == 0:
                        pct = 100.0
                    else:
                        pct = round(min(100.0, (rpm / max_rpm) * 100.0), 1) if max_rpm > 0 else 0.0

                    if pwm_enable == 0:
                        mode = "max"
                    elif pwm_enable == 1 and supports_pwm:
                        mode = "manual"
                    else:
                        mode = "auto"

                    fans.append(
                        FanInfo(
                            id=fan_id,
                            name=_friendly_fan_name(raw_label, chip, idx, lang=lang),
                            chip=chip,
                            rpm=rpm,
                            max_rpm=max_rpm,
                            percent=pct,
                            mode=mode,
                            supports_pwm=supports_pwm,
                            supports_boost=supports_boost,
                            hwmon_dir=str(hdir),
                            pwm_path=str(pwm_file) if supports_pwm else None,
                            pwm_enable_path=str(pwm_enable_file) if supports_boost else None,
                        )
                    )

                # Also check standalone pwmN without fanN_input (some GPUs/motherboards)
                for ppath in sorted(hdir.glob("pwm[0-9]*")):
                    m = re.match(r"pwm(\d+)$", ppath.name)
                    if not m:
                        continue
                    idx = int(m.group(1))
                    if idx in seen_pwm_indices:
                        continue
                    pwm_val = _read_int(ppath) or 0
                    pwm_en_file = hdir / f"pwm{idx}_enable"
                    pwm_en = _read_int(pwm_en_file) if pwm_en_file.exists() else None
                    pct = round((pwm_val / 255.0) * 100.0, 1)
                    mode = "max" if pwm_en == 0 else ("manual" if pwm_en == 1 else "auto")
                    fans.append(
                        FanInfo(
                            id=f"{hdir.name}:pwm{idx}",
                            name=_friendly_fan_name("", chip, idx, lang=lang),
                            chip=chip,
                            rpm=int(pct * 32),
                            max_rpm=3200,
                            percent=pct,
                            mode=mode,
                            supports_pwm=True,
                            supports_boost=pwm_en_file.exists(),
                            hwmon_dir=str(hdir),
                            pwm_path=str(ppath),
                            pwm_enable_path=str(pwm_en_file) if pwm_en_file.exists() else None,
                        )
                    )

                # Discover temperature sensors
                for tpath in sorted(hdir.glob("temp*_input")):
                    m = re.match(r"temp(\d+)_input$", tpath.name)
                    if not m:
                        continue
                    idx = int(m.group(1))
                    raw_milli = _read_int(tpath)
                    if raw_milli is None or raw_milli <= -50000 or raw_milli > 150000:
                        continue
                    temp_c = round(raw_milli / 1000.0, 1)
                    raw_label = _read_text(hdir / f"temp{idx}_label") or ""
                    crit_raw = _read_int(hdir / f"temp{idx}_crit")
                    max_raw = _read_int(hdir / f"temp{idx}_max")
                    crit_c = round(crit_raw / 1000.0, 1) if crit_raw and crit_raw > 0 else None
                    max_c = round(max_raw / 1000.0, 1) if max_raw and max_raw > 0 else None

                    # Aggregate individual CPU cores into one clean "CPU Núcleos (Máx)" tile to keep UI Apple-clean
                    if chip.lower() == "coretemp" and raw_label.lower().startswith("core "):
                        core_temps.append(temp_c)
                        core_crit = core_crit or crit_c
                        core_max = core_max or max_c
                        continue

                    friendly, cat = _classify_sensor(chip, raw_label, lang=lang)
                    temps.append(
                        TempSensor(
                            id=f"{hdir.name}:temp{idx}",
                            label=friendly,
                            chip=chip,
                            temp_c=temp_c,
                            crit_c=crit_c,
                            max_c=max_c,
                            category=cat,
                        )
                    )

        if core_temps:
            temps.append(
                TempSensor(
                    id="coretemp:cores_max",
                    label=tr(lang, "sensor_cpu_cores", count=len(core_temps)),
                    chip="coretemp",
                    temp_c=round(max(core_temps), 1),
                    crit_c=core_crit,
                    max_c=core_max,
                    category="cpu",
                )
            )

        # Sort sensors nicely: CPU first, then GPU, then NVMe, then system
        cat_order = {"cpu": 0, "gpu": 1, "nvme": 2, "system": 3}
        temps.sort(key=lambda s: (cat_order.get(s.category, 9), s.label))

        return TelemetrySnapshot(
            timestamp=time.time(),
            fans=fans,
            temps=temps,
            platform_thermal=self._detect_platform_thermal(),
            kernel_release=self._kernel,
            distro_name=self._distro,
            is_demo=False,
        )

    def _helper_executable(self) -> Optional[Path]:
        for candidate in (HELPER_PKG_PATH, HELPER_INSTALLED_PATH, HELPER_LOCAL_PATH):
            if candidate.exists() and os.access(candidate, os.X_OK):
                return candidate
        return None

    def write_sysfs_batch(self, operations: List[Tuple[str, str]], lang: str = "es") -> Tuple[bool, str]:
        """Write one or more (sysfs_path, value) pairs directly or via pkexec aero-helper."""
        en = lang == "en"
        if not operations:
            return True, ("No changes." if en else "Sin cambios.")

        # Check if all target files are directly writable (e.g., udev rule or root)
        all_direct = all(os.access(path, os.W_OK) for path, _ in operations)
        if all_direct:
            try:
                for path, value in operations:
                    Path(path).write_text(f"{value}\n", encoding="utf-8")
                return True, ("Applied directly to hardware." if en else "Aplicado directamente al hardware.")
            except OSError as exc:
                return False, (f"sysfs write error: {exc}" if en else f"Error de escritura sysfs: {exc}")

        helper = self._helper_executable()
        pkexec = shutil.which("pkexec")
        if not helper or not pkexec:
            return (
                False,
                (
                    "Administrator permission required (pkexec + aero-helper). Run install.sh or use Simulation Mode."
                    if en
                    else "Se requieren permisos de administrador (pkexec + aero-helper). Ejecuta install.sh o usa el Modo Simulación."
                ),
            )

        args = [pkexec, str(helper)]
        for path, value in operations:
            args.extend(["--set", f"{path}={value}"])

        try:
            proc = subprocess.run(args, capture_output=True, text=True, timeout=30)
            if proc.returncode == 0:
                return True, (
                    "Setting applied to hardware controller."
                    if en
                    else "Ajuste aplicado al controlador de hardware."
                )
            err = (proc.stderr or proc.stdout or "").strip()
            if proc.returncode in (126, 127):
                return False, ("Authentication canceled by user." if en else "Autenticación cancelada por el usuario.")
            return False, err or (
                f"Failed to run aero-helper (exit {proc.returncode})."
                if en
                else f"Error al ejecutar aero-helper (código {proc.returncode})."
            )
        except subprocess.TimeoutExpired:
            return False, ("Authorization timed out." if en else "Tiempo de espera agotado en la autorización.")
        except OSError as exc:
            return False, (f"Could not invoke pkexec: {exc}" if en else f"No se pudo invocar pkexec: {exc}")

    def apply_profile(
        self, profile: str, fan: Optional[FanInfo], snap: TelemetrySnapshot, lang: str = "es"
    ) -> Tuple[bool, str]:
        """Apply high-level Apple-style profile ('auto', 'silent', 'balanced', 'performance', 'max')."""
        en = lang == "en"
        ops: List[Tuple[str, str]] = []
        pt = snap.platform_thermal

        if profile == "max":
            if fan and fan.pwm_enable_path:
                ops.append((fan.pwm_enable_path, "0"))
            elif fan and fan.pwm_path:
                if fan.pwm_enable_path:
                    ops.append((fan.pwm_enable_path, "1"))
                ops.append((fan.pwm_path, "255"))
            if pt.backend == "asus-nb-wmi" and pt.control_path:
                ops.append((pt.control_path, "1"))
            elif pt.backend == "acpi" and pt.control_path and "performance" in pt.available_profiles:
                ops.append((pt.control_path, "performance"))
        elif profile == "auto":
            if fan and fan.pwm_enable_path:
                ops.append((fan.pwm_enable_path, "2"))
            if pt.backend == "asus-nb-wmi" and pt.control_path:
                ops.append((pt.control_path, "0"))
            elif pt.backend == "acpi" and pt.control_path and "balanced" in pt.available_profiles:
                ops.append((pt.control_path, "balanced"))
        elif profile in ("silent", "balanced", "performance"):
            if fan and fan.pwm_enable_path and not fan.supports_pwm:
                ops.append((fan.pwm_enable_path, "2"))

            if pt.backend == "asus-nb-wmi" and pt.control_path:
                asus_map = {"silent": "2", "balanced": "0", "performance": "1"}
                ops.append((pt.control_path, asus_map[profile]))
            elif pt.backend == "acpi" and pt.control_path:
                choices = (_read_text(ACPI_CHOICES_PATH) or "").split()
                if profile == "silent":
                    target = "quiet" if "quiet" in choices else ("low-power" if "low-power" in choices else "balanced")
                else:
                    target = profile if profile in choices else "balanced"
                ops.append((pt.control_path, target))
            elif fan and fan.supports_pwm and fan.pwm_path:
                preset_pct = {"silent": 30, "balanced": 52, "performance": 78}[profile]
                pwm_val = int(round((preset_pct / 100.0) * 255))
                if fan.pwm_enable_path:
                    ops.append((fan.pwm_enable_path, "1"))
                ops.append((fan.pwm_path, str(pwm_val)))

        if not ops:
            return False, (
                "This device does not expose writable controls for the selected profile."
                if en
                else "Este dispositivo no expone controles modificables para el perfil seleccionado."
            )
        return self.write_sysfs_batch(ops, lang=lang)

    def set_manual_percent(self, fan: FanInfo, percent: float, lang: str = "es") -> Tuple[bool, str]:
        """Set exact PWM duty percentage (0..100) for a fan that supports manual PWM."""
        en = lang == "en"
        clamped = max(0.0, min(100.0, float(percent)))
        if fan.supports_pwm and fan.pwm_path:
            pwm_val = int(round((clamped / 100.0) * 255))
            ops: List[Tuple[str, str]] = []
            if fan.pwm_enable_path:
                ops.append((fan.pwm_enable_path, "1"))
            ops.append((fan.pwm_path, str(pwm_val)))
            return self.write_sysfs_batch(ops, lang=lang)

        if fan.supports_boost and fan.pwm_enable_path:
            if clamped >= 92.0:
                return self.write_sysfs_batch([(fan.pwm_enable_path, "0")], lang=lang)
            return (
                False,
                (
                    "This laptop EC only supports thermal profiles and 100% Turbo (no intermediate PWM)."
                    if en
                    else "El EC de esta laptop solo permite perfiles térmicos y Turbo 100% (sin PWM intermedio)."
                ),
            )
        return False, (
            "This fan is read-only in the current kernel."
            if en
            else "Este ventilador es de solo lectura en el kernel actual."
        )


class DemoHardwareBackend:
    """Realistic thermal & multi-fan physics simulator for previewing Aero without root."""

    def __init__(self) -> None:
        self._kernel = platform.release()
        self._distro = detect_distro_name()
        self._start = time.time()
        self._profile = "balanced"
        self._fan_targets: Dict[str, float] = {
            "demo:cpu": 38.0,
            "demo:gpu": 32.0,
            "demo:chassis": 35.0,
        }
        self._fan_actual: Dict[str, float] = dict(self._fan_targets)
        self._fan_modes: Dict[str, str] = {
            "demo:cpu": "auto",
            "demo:gpu": "auto",
            "demo:chassis": "auto",
        }
        self._cpu_temp = 52.0
        self._gpu_temp = 46.0
        self._nvme_temp = 39.0
        self._board_temp = 36.0

    def read_snapshot(self, lang: str = "es") -> TelemetrySnapshot:
        t = time.time() - self._start
        # Gentle synthetic workload wave
        load_wave = 0.5 + 0.5 * math.sin(t * 0.28) + 0.2 * math.sin(t * 0.91)
        avg_cooling = (self._fan_actual["demo:cpu"] * 0.65 + self._fan_actual["demo:chassis"] * 0.35) / 100.0

        # Equilibrium temperature drops as fan duty rises
        target_cpu = 74.0 + load_wave * 11.0 - avg_cooling * 32.0
        target_gpu = 64.0 + load_wave * 8.0 - (self._fan_actual["demo:gpu"] / 100.0) * 26.0
        target_nvme = 44.0 - (self._fan_actual["demo:chassis"] / 100.0) * 9.0
        target_board = 41.0 - avg_cooling * 8.0

        self._cpu_temp += (target_cpu - self._cpu_temp) * 0.22 + random.uniform(-0.3, 0.3)
        self._gpu_temp += (target_gpu - self._gpu_temp) * 0.20 + random.uniform(-0.25, 0.25)
        self._nvme_temp += (target_nvme - self._nvme_temp) * 0.15 + random.uniform(-0.15, 0.15)
        self._board_temp += (target_board - self._board_temp) * 0.15 + random.uniform(-0.15, 0.15)

        # Auto mode tracks temperature naturally
        for fid, mode in self._fan_modes.items():
            if mode == "auto":
                base_t = self._cpu_temp if fid != "demo:gpu" else self._gpu_temp
                self._fan_targets[fid] = max(20.0, min(95.0, (base_t - 32.0) * 1.45))
            # Smooth physical inertia of fan blades
            self._fan_actual[fid] += (self._fan_targets[fid] - self._fan_actual[fid]) * 0.35

        specs = [
            ("demo:cpu", tr(lang, "fan_cpu"), "cachy-ec-pwm", 5400),
            ("demo:gpu", tr(lang, "fan_gpu"), "amdgpu-pwm", 3800),
            ("demo:chassis", tr(lang, "fan_chassis_front"), "nct6775-pwm", 2200),
        ]
        fans = []
        for fid, name, chip, max_rpm in specs:
            pct = round(max(0.0, min(100.0, self._fan_actual[fid])), 1)
            rpm = int(round((pct / 100.0) * max_rpm + random.uniform(-18, 18))) if pct > 3 else 0
            fans.append(
                FanInfo(
                    id=fid,
                    name=name,
                    chip=chip,
                    rpm=max(0, rpm),
                    max_rpm=max_rpm,
                    percent=pct,
                    mode=self._fan_modes[fid],
                    supports_pwm=True,
                    supports_boost=True,
                )
            )

        temps = [
            TempSensor("demo:cpu_pkg", tr(lang, "sensor_cpu_pkg"), "coretemp", round(self._cpu_temp, 1), crit_c=100.0, max_c=95.0, category="cpu"),
            TempSensor("demo:gpu_core", tr(lang, "sensor_gpu_core"), "amdgpu", round(self._gpu_temp, 1), crit_c=95.0, max_c=88.0, category="gpu"),
            TempSensor("demo:nvme", tr(lang, "sensor_nvme"), "nvme", round(self._nvme_temp, 1), crit_c=82.0, max_c=74.0, category="nvme"),
            TempSensor("demo:board", tr(lang, "sensor_board_vrm"), "acpitz", round(self._board_temp, 1), crit_c=90.0, max_c=80.0, category="system"),
        ]
        return TelemetrySnapshot(
            timestamp=time.time(),
            fans=fans,
            temps=temps,
            platform_thermal=PlatformThermal(
                backend="acpi",
                current_profile=self._profile,
                available_profiles=["silent", "balanced", "performance"],
            ),
            kernel_release=self._kernel,
            distro_name=self._distro,
            is_demo=True,
        )

    def apply_profile(
        self, profile: str, fan: Optional[FanInfo], _snap: TelemetrySnapshot, lang: str = "es"
    ) -> Tuple[bool, str]:
        if profile == "auto":
            self._profile = "balanced"
            for fid in self._fan_modes:
                self._fan_modes[fid] = "auto"
            return True, (
                "Auto mode enabled (Simulation)." if lang == "en" else "Modo automático activado (Simulación)."
            )
        if profile == "max":
            self._profile = "performance"
            for fid in self._fan_modes:
                self._fan_modes[fid] = "max"
                self._fan_targets[fid] = 100.0
            return True, (
                "Turbo 100% speed enabled (Simulation)."
                if lang == "en"
                else "Velocidad máxima Turbo activada (Simulación)."
            )
        presets = {"silent": 26.0, "balanced": 50.0, "performance": 78.0}
        if profile in presets:
            self._profile = profile
            for fid in self._fan_modes:
                self._fan_modes[fid] = "manual"
                self._fan_targets[fid] = presets[profile]
            pname = tr(lang, f"profile_{profile}")
            return True, (
                f"{pname} profile applied (Simulation)."
                if lang == "en"
                else f"Perfil {pname} aplicado (Simulación)."
            )
        return False, ("Unknown profile." if lang == "en" else "Perfil desconocido.")

    def set_manual_percent(self, fan: FanInfo, percent: float, lang: str = "es") -> Tuple[bool, str]:
        clamped = max(0.0, min(100.0, float(percent)))
        self._fan_modes[fan.id] = "manual"
        self._fan_targets[fan.id] = clamped
        return True, (
            f"{fan.name} set to {int(round(clamped))}% (Simulation)."
            if lang == "en"
            else f"{fan.name} ajustado a {int(round(clamped))}% (Simulación)."
        )

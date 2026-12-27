"""Internationalization (Spanish & English) support for Aero Fan Control."""

from __future__ import annotations

import locale
import os
from typing import Dict

SUPPORTED_LANGUAGES = ("es", "en")

STRINGS: Dict[str, Dict[str, str]] = {
    "es": {
        "window_title": "Aero — Control de Ventiladores",
        "brand_subtitle": "Control Térmico · v{version}",
        "status_real": "Hardware Real",
        "status_demo": "Simulación",
        "btn_demo_off": "Modo Simulación",
        "btn_demo_on": "Simulación Activa",
        "tip_demo": "Alternar entre sensores reales de CachyOS y simulación interactiva de 3 ventiladores PWM",
        "btn_restore_auto": "Restaurar Auto",
        "tip_restore_auto": "Devolver el control automático de fábrica al EC / kernel",
        "btn_theme_light": "Claro",
        "btn_theme_dark": "Oscuro",
        "tip_theme": "Cambiar apariencia macOS Claro / Oscuro",
        "btn_lang_switch": "EN",
        "tip_lang": "Cambiar idioma entre Español e Inglés",
        "btn_donate_header": "♥ Donar",
        "tip_donate": "Apoyar al desarrollador vía PayPal ({email})",
        "btn_donate_sidebar": "♥ Apoyar por PayPal",
        "sec_fans": "VENTILADORES",
        "sec_thermal_summary": "RESUMEN TÉRMICO",
        "sec_sensors_realtime": "SENSORES TÉRMICOS EN TIEMPO REAL",
        "no_fans_sidebar": "Sin ventiladores hwmon detectados.\nPrueba el Modo Simulación.",
        "no_fan_hero": "Sin ventilador detectado",
        "driver_sim": "Simulador PWM Interactivo",
        "driver_hwmon": "Térmica: Linux hwmon",
        "driver_backend": "Térmica: {backend}",
        "chip_max_rpm": "{chip} · máx ~{max_rpm:,} RPM",
        "profile_auto": "Auto",
        "profile_silent": "Silencio",
        "profile_balanced": "Equilibrado",
        "profile_performance": "Rendimiento",
        "profile_max": "Máximo",
        "mode_max": "Turbo 100%",
        "mode_curve": "Curva Activa",
        "mode_manual": "Control Manual",
        "mode_silent": "Perfil Silencio",
        "mode_balanced": "Perfil Equilibrado",
        "mode_performance": "Perfil Rendimiento",
        "mode_auto": "Automático EC",
        "mode_default": "Automático",
        "manual_pwm_label": "Velocidad Manual (PWM)",
        "ec_notice": "Este controlador EC gestiona perfiles térmicos y Turbo 100%. Activa Modo Simulación para probar PWM libre.",
        "curve_title": "Curva Térmica Inteligente",
        "curve_subtitle": "Arrastra los nodos para diseñar la respuesta acústica del ventilador",
        "curve_enable": "Activar",
        "preset_quiet": "Silenciosa",
        "preset_balanced": "Equilibrada",
        "preset_performance": "Rendimiento",
        "hysteresis_label": "Histéresis:",
        "safety_pill": "Protección ≥ {temp}°C",
        "temp_high": "Alto",
        "temp_warm": "Templado",
        "temp_optimal": "Óptimo",
        "sensor_max_crit": "Máx {crit}°C",
        "toast_demo_on": "Modo Simulación activado (3 ventiladores PWM interactivos).",
        "toast_demo_off": "Conectado a los sensores reales de CachyOS.",
        "toast_warning": "Aviso: {msg}",
        "toast_curve_loaded": "Curva «{name}» cargada.",
        "toast_curve_ec_only": "El EC de esta laptop no expone PWM continuo. Usa los perfiles o prueba el Modo Simulación.",
        "toast_curve_enabled": "Curva térmica inteligente activada.",
        "toast_lang_changed": "Idioma cambiado a Español.",
        "toast_copied": "Copiado: {email}",
        "toast_opening_paypal": "Abriendo PayPal en tu navegador… ¡Gracias por tu apoyo!",
        # Donation dialog
        "donate_window_title": "Apoyar a Aero",
        "donate_header": "Donar al desarrollador",
        "donate_heading": "Apoya el desarrollo de Aero",
        "donate_desc": "Si Aero te ayuda a mantener tu equipo en CachyOS fresco y silencioso, puedes invitar un café al desarrollador mediante PayPal.",
        "donate_amount_free": "Libre",
        "donate_paypal_label": "Cuenta PayPal",
        "donate_copy": "Copiar",
        "donate_cta": "Donar con PayPal",
        "donate_paypal_item": "Donación a Aero Fan Control para CachyOS Linux",
        # Friendly hardware labels
        "fan_cpu": "Ventilador CPU",
        "fan_gpu": "Ventilador GPU",
        "fan_aux": "Ventilador Auxiliar",
        "fan_pump": "Bomba Líquida AIO",
        "fan_chassis": "Chasis {index}",
        "fan_chassis_front": "Chasis Frontal",
        "fan_generic": "Ventilador {index} ({chip})",
        "sensor_cpu_pkg": "CPU Paquete",
        "sensor_cpu_cores": "CPU Núcleos ({count})",
        "sensor_gpu_hotspot": "GPU Hotspot",
        "sensor_gpu_core": "GPU Núcleo",
        "sensor_nvme": "SSD NVMe",
        "sensor_acpi": "Zona Térmica ACPI",
        "sensor_wifi": "Módulo Wi-Fi",
        "sensor_board_vrm": "Placa / VRM",
    },
    "en": {
        "window_title": "Aero — Fan Control",
        "brand_subtitle": "Thermal Control · v{version}",
        "status_real": "Real Hardware",
        "status_demo": "Simulation",
        "btn_demo_off": "Simulation Mode",
        "btn_demo_on": "Simulation Active",
        "tip_demo": "Switch between real CachyOS hardware sensors and an interactive 3-fan PWM simulator",
        "btn_restore_auto": "Restore Auto",
        "tip_restore_auto": "Return fan control back to default automatic EC / kernel mode",
        "btn_theme_light": "Light",
        "btn_theme_dark": "Dark",
        "tip_theme": "Toggle macOS Light / Dark appearance",
        "btn_lang_switch": "ES",
        "tip_lang": "Switch language between English and Spanish",
        "btn_donate_header": "♥ Donate",
        "tip_donate": "Support the developer via PayPal ({email})",
        "btn_donate_sidebar": "♥ Support via PayPal",
        "sec_fans": "FANS",
        "sec_thermal_summary": "THERMAL SUMMARY",
        "sec_sensors_realtime": "REAL-TIME THERMAL SENSORS",
        "no_fans_sidebar": "No hwmon fans detected.\nTry Simulation Mode.",
        "no_fan_hero": "No fan detected",
        "driver_sim": "Interactive PWM Simulator",
        "driver_hwmon": "Thermal: Linux hwmon",
        "driver_backend": "Thermal: {backend}",
        "chip_max_rpm": "{chip} · max ~{max_rpm:,} RPM",
        "profile_auto": "Auto",
        "profile_silent": "Silent",
        "profile_balanced": "Balanced",
        "profile_performance": "Performance",
        "profile_max": "Max",
        "mode_max": "Turbo 100%",
        "mode_curve": "Active Curve",
        "mode_manual": "Manual Control",
        "mode_silent": "Silent Profile",
        "mode_balanced": "Balanced Profile",
        "mode_performance": "Performance Profile",
        "mode_auto": "EC Auto",
        "mode_default": "Automatic",
        "manual_pwm_label": "Manual Speed (PWM)",
        "ec_notice": "This EC controller manages thermal profiles and 100% Turbo. Enable Simulation Mode to test continuous PWM.",
        "curve_title": "Smart Thermal Curve",
        "curve_subtitle": "Drag control nodes to sculpt your fan's acoustic response",
        "curve_enable": "Enable",
        "preset_quiet": "Quiet",
        "preset_balanced": "Balanced",
        "preset_performance": "Performance",
        "hysteresis_label": "Hysteresis:",
        "safety_pill": "Safety ≥ {temp}°C",
        "temp_high": "High",
        "temp_warm": "Warm",
        "temp_optimal": "Optimal",
        "sensor_max_crit": "Max {crit}°C",
        "toast_demo_on": "Simulation Mode enabled (3 interactive PWM fans).",
        "toast_demo_off": "Connected to live CachyOS hardware sensors.",
        "toast_warning": "Notice: {msg}",
        "toast_curve_loaded": "«{name}» curve loaded.",
        "toast_curve_ec_only": "This laptop EC does not expose continuous PWM. Use thermal profiles or try Simulation Mode.",
        "toast_curve_enabled": "Smart thermal curve enabled.",
        "toast_lang_changed": "Language switched to English.",
        "toast_copied": "Copied: {email}",
        "toast_opening_paypal": "Opening PayPal in your browser… Thank you for your support!",
        # Donation dialog
        "donate_window_title": "Support Aero",
        "donate_header": "Support the Developer",
        "donate_heading": "Support Aero Development",
        "donate_desc": "If Aero helps keep your CachyOS laptop or PC cool and quiet, you can buy the developer a coffee via PayPal.",
        "donate_amount_free": "Custom",
        "donate_paypal_label": "PayPal Account",
        "donate_copy": "Copy",
        "donate_cta": "Donate with PayPal",
        "donate_paypal_item": "Donation to Aero Fan Control for CachyOS Linux",
        # Friendly hardware labels
        "fan_cpu": "CPU Fan",
        "fan_gpu": "GPU Fan",
        "fan_aux": "Auxiliary Fan",
        "fan_pump": "AIO Liquid Pump",
        "fan_chassis": "Chassis {index}",
        "fan_chassis_front": "Front Chassis",
        "fan_generic": "Fan {index} ({chip})",
        "sensor_cpu_pkg": "CPU Package",
        "sensor_cpu_cores": "CPU Cores ({count})",
        "sensor_gpu_hotspot": "GPU Hotspot",
        "sensor_gpu_core": "GPU Core",
        "sensor_nvme": "NVMe SSD",
        "sensor_acpi": "ACPI Thermal Zone",
        "sensor_wifi": "Wi-Fi Module",
        "sensor_board_vrm": "Board / VRM",
    },
}


def detect_system_language() -> str:
    """Detect preferred language ('es' or 'en') from system environment."""
    candidates = [
        os.environ.get("LC_ALL", ""),
        os.environ.get("LC_MESSAGES", ""),
        os.environ.get("LANG", ""),
    ]
    try:
        loc = locale.getlocale()[0]
        if loc:
            candidates.append(loc)
    except Exception:
        pass

    for entry in candidates:
        low = entry.lower()
        if low.startswith("es"):
            return "es"
        if low.startswith("en"):
            return "en"
    return "es"


def normalize_language(lang: str | None) -> str:
    if lang and lang.lower().startswith("en"):
        return "en"
    if lang and lang.lower().startswith("es"):
        return "es"
    return detect_system_language()


def tr(lang: str, key: str, **kwargs) -> str:
    """Translate a key into the selected language ('es' or 'en') with formatting."""
    code = "en" if lang == "en" else "es"
    table = STRINGS.get(code, STRINGS["es"])
    template = table.get(key) or STRINGS["es"].get(key) or key
    return template.format(**kwargs) if kwargs else template

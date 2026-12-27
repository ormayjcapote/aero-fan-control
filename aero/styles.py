"""Apple macOS Sequoia / Control Center inspired GTK4 CSS themes (Dark & Light)."""

from __future__ import annotations

BASE_CSS = """
window, .aero-window {
    font-family: "SF Pro Display", "SF Pro Text", "Adwaita Sans", "Inter", "Cantarell", sans-serif;
}

.tabular {
    font-feature-settings: "tnum" 1;
}

.aero-header {
    min-height: 48px;
    padding: 4px 12px;
    box-shadow: none;
}

.aero-brand-title {
    font-size: 18px;
    font-weight: 700;
    letter-spacing: -0.02em;
}

.aero-brand-sub {
    font-size: 11px;
    font-weight: 500;
    opacity: 0.62;
}

.aero-section-label {
    font-size: 10.5px;
    font-weight: 700;
    letter-spacing: 0.08em;
    opacity: 0.50;
    margin-top: 8px;
    margin-bottom: 4px;
    margin-left: 6px;
}

.aero-card {
    border-radius: 18px;
    padding: 20px;
}

.aero-card-compact {
    border-radius: 16px;
    padding: 15px 16px;
}

.aero-card-title {
    font-size: 15px;
    font-weight: 700;
    letter-spacing: -0.015em;
}

.aero-card-subtitle {
    font-size: 12px;
    font-weight: 500;
    opacity: 0.60;
}

.aero-hero-rpm {
    font-size: 44px;
    font-weight: 700;
    letter-spacing: -0.035em;
    font-feature-settings: "tnum" 1;
}

.aero-hero-unit {
    font-size: 15px;
    font-weight: 600;
    opacity: 0.55;
    margin-bottom: 8px;
    margin-left: 4px;
}

.aero-temp-big {
    font-size: 28px;
    font-weight: 700;
    letter-spacing: -0.03em;
    font-feature-settings: "tnum" 1;
}

.aero-fan-row {
    border-radius: 13px;
    padding: 11px 12px;
    margin-bottom: 6px;
    transition: background-color 150ms ease, border-color 150ms ease;
}

.aero-fan-row-name {
    font-size: 13px;
    font-weight: 600;
}

.aero-fan-row-meta {
    font-size: 11.5px;
    font-weight: 500;
    opacity: 0.62;
    font-feature-settings: "tnum" 1;
}

.aero-pill {
    border-radius: 999px;
    padding: 4px 10px;
    font-size: 11.5px;
    font-weight: 600;
    font-feature-settings: "tnum" 1;
}

.aero-pill-blue {
    background-color: rgba(10, 132, 255, 0.16);
    color: #0A84FF;
}

.aero-pill-green {
    background-color: rgba(48, 209, 88, 0.16);
    color: #30D158;
}

.aero-pill-orange {
    background-color: rgba(255, 159, 10, 0.17);
    color: #FF9F0A;
}

.aero-pill-red {
    background-color: rgba(255, 69, 58, 0.18);
    color: #FF453A;
}

.aero-pill-neutral {
    background-color: rgba(142, 142, 147, 0.16);
    color: #98989D;
}

/* Apple Segmented Control */
.aero-segmented {
    border-radius: 12px;
    padding: 3px;
}

button.aero-seg-btn {
    border-radius: 9px;
    padding: 7px 13px;
    font-size: 12.5px;
    font-weight: 600;
    border: none;
    background: transparent;
    box-shadow: none;
    min-height: 30px;
    transition: background-color 160ms ease, color 160ms ease, box-shadow 160ms ease;
}

button.aero-seg-btn.active {
    background-color: #0A84FF;
    color: #FFFFFF;
    box-shadow: 0 2px 8px rgba(10, 132, 255, 0.35);
}

button.aero-seg-btn.active label {
    color: #FFFFFF;
}

/* Small preset pill buttons */
.aero-chip-btn {
    border-radius: 999px;
    padding: 4px 12px;
    font-size: 11.5px;
    font-weight: 600;
    min-height: 26px;
    box-shadow: none;
}

/* Header tool pills */
.aero-header-btn {
    border-radius: 999px;
    padding: 5px 12px;
    font-size: 12px;
    font-weight: 600;
    min-height: 30px;
    box-shadow: none;
}

/* Apple Control Center thick pill slider */
scale.aero-slider trough {
    min-height: 12px;
    border-radius: 999px;
}

scale.aero-slider highlight {
    min-height: 12px;
    border-radius: 999px;
    background-image: linear-gradient(90deg, #0A84FF, #5AC8FA);
}

scale.aero-slider slider {
    min-width: 22px;
    min-height: 22px;
    margin: -6px;
    border-radius: 999px;
    background-color: #FFFFFF;
    border: 1px solid rgba(0, 0, 0, 0.14);
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.28);
}

/* iOS / macOS Switch */
switch.aero-switch {
    border-radius: 999px;
    min-width: 44px;
    min-height: 24px;
}

switch.aero-switch:checked {
    background-color: #30D158;
}

.aero-info-banner {
    border-radius: 12px;
    padding: 10px 13px;
    font-size: 12px;
}

.aero-sidebar-footer {
    border-radius: 14px;
    padding: 12px 13px;
}

/* Apple-style Donate & Primary CTA controls */
.aero-donate-btn {
    border-radius: 999px;
    padding: 5px 13px;
    font-size: 12px;
    font-weight: 600;
    min-height: 30px;
    box-shadow: none;
    background-color: rgba(255, 55, 95, 0.14);
    border: 1px solid rgba(255, 55, 95, 0.34);
    color: #FF375F;
    transition: background-color 150ms ease, border-color 150ms ease;
}

.aero-donate-btn:hover {
    background-color: rgba(255, 55, 95, 0.22);
    border-color: rgba(255, 55, 95, 0.52);
}

.aero-primary-btn {
    border-radius: 12px;
    padding: 10px 18px;
    font-size: 13.5px;
    font-weight: 700;
    min-height: 40px;
    border: none;
    background-image: linear-gradient(180deg, #1E90FF, #007AFF);
    color: #FFFFFF;
    box-shadow: 0 4px 14px rgba(0, 122, 255, 0.35);
}

.aero-primary-btn:hover {
    background-image: linear-gradient(180deg, #339CFF, #0A84FF);
}

.aero-paypal-box {
    border-radius: 12px;
    padding: 10px 14px;
}

.aero-mono {
    font-family: "SF Mono", "Adwaita Mono", "JetBrains Mono", monospace;
    font-size: 13px;
    font-weight: 600;
}
"""

DARK_CSS = BASE_CSS + """
window, .aero-window {
    background-color: #141416;
    color: #F5F5F7;
}

.aero-header {
    background-color: #1A1A1E;
    border-bottom: 1px solid rgba(255, 255, 255, 0.07);
    color: #F5F5F7;
}

.aero-sidebar {
    background-color: #18181C;
    border-right: 1px solid rgba(255, 255, 255, 0.07);
}

.aero-main-bg {
    background-color: #121215;
}

.aero-card, .aero-card-compact {
    background-color: #1E1E23;
    border: 1px solid rgba(255, 255, 255, 0.085);
    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.30);
}

.aero-fan-row {
    background-color: rgba(255, 255, 255, 0.03);
    border: 1px solid rgba(255, 255, 255, 0.05);
}

.aero-fan-row:hover {
    background-color: rgba(255, 255, 255, 0.065);
}

.aero-fan-row.selected {
    background-color: rgba(10, 132, 255, 0.16);
    border: 1px solid rgba(10, 132, 255, 0.48);
}

.aero-segmented {
    background-color: #141418;
    border: 1px solid rgba(255, 255, 255, 0.07);
}

button.aero-seg-btn {
    color: rgba(245, 245, 247, 0.82);
}

button.aero-seg-btn:hover:not(.active) {
    background-color: rgba(255, 255, 255, 0.07);
    color: #FFFFFF;
}

.aero-chip-btn {
    background-color: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.08);
    color: #E5E5EA;
}

.aero-chip-btn:hover {
    background-color: rgba(255, 255, 255, 0.13);
}

.aero-chip-btn.active {
    background-color: rgba(10, 132, 255, 0.22);
    border-color: rgba(10, 132, 255, 0.55);
    color: #64D2FF;
}

.aero-header-btn {
    background-color: rgba(255, 255, 255, 0.07);
    border: 1px solid rgba(255, 255, 255, 0.09);
    color: #F5F5F7;
}

.aero-header-btn:hover {
    background-color: rgba(255, 255, 255, 0.13);
}

.aero-header-btn.demo-active {
    background-color: rgba(10, 132, 255, 0.22);
    border-color: rgba(10, 132, 255, 0.50);
    color: #64D2FF;
}

scale.aero-slider trough {
    background-color: rgba(255, 255, 255, 0.11);
}

.aero-info-banner {
    background-color: rgba(10, 132, 255, 0.11);
    border: 1px solid rgba(10, 132, 255, 0.25);
    color: #A9D4FF;
}

.aero-sidebar-footer {
    background-color: rgba(255, 255, 255, 0.035);
    border: 1px solid rgba(255, 255, 255, 0.06);
}

.aero-paypal-box {
    background-color: rgba(255, 255, 255, 0.05);
    border: 1px solid rgba(255, 255, 255, 0.09);
}
"""

LIGHT_CSS = BASE_CSS + """
window, .aero-window {
    background-color: #F5F5F7;
    color: #1D1D1F;
}

.aero-header {
    background-color: #FBFBFD;
    border-bottom: 1px solid rgba(0, 0, 0, 0.07);
    color: #1D1D1F;
}

.aero-sidebar {
    background-color: #ECECF0;
    border-right: 1px solid rgba(0, 0, 0, 0.07);
}

.aero-main-bg {
    background-color: #F5F5F7;
}

.aero-card, .aero-card-compact {
    background-color: #FFFFFF;
    border: 1px solid rgba(0, 0, 0, 0.065);
    box-shadow: 0 4px 18px rgba(0, 0, 0, 0.045);
}

.aero-fan-row {
    background-color: rgba(255, 255, 255, 0.55);
    border: 1px solid rgba(0, 0, 0, 0.05);
}

.aero-fan-row:hover {
    background-color: rgba(255, 255, 255, 0.88);
}

.aero-fan-row.selected {
    background-color: rgba(0, 122, 255, 0.12);
    border: 1px solid rgba(0, 122, 255, 0.45);
}

.aero-segmented {
    background-color: #E8E8ED;
    border: 1px solid rgba(0, 0, 0, 0.05);
}

button.aero-seg-btn:not(.active),
button.aero-seg-btn:not(.active) label {
    color: #1D1D1F;
}

button.aero-seg-btn:hover:not(.active) {
    background-color: rgba(0, 0, 0, 0.06);
    color: #1D1D1F;
}

button.aero-seg-btn.active {
    background-color: #007AFF;
    color: #FFFFFF;
    box-shadow: 0 2px 8px rgba(0, 122, 255, 0.30);
}

button.aero-seg-btn.active label {
    color: #FFFFFF;
}

switch.aero-switch {
    background-color: #D1D1D6;
}

switch.aero-switch:checked {
    background-color: #34C759;
}

.aero-chip-btn {
    background-color: #EFEFF4;
    border: 1px solid rgba(0, 0, 0, 0.06);
    color: #1D1D1F;
}

.aero-chip-btn:hover {
    background-color: #E3E3EA;
}

.aero-chip-btn.active {
    background-color: rgba(0, 122, 255, 0.14);
    border-color: rgba(0, 122, 255, 0.45);
    color: #007AFF;
}

.aero-header-btn {
    background-color: #EFEFF4;
    border: 1px solid rgba(0, 0, 0, 0.07);
    color: #1D1D1F;
}

.aero-header-btn:hover {
    background-color: #E4E4EC;
}

.aero-header-btn.demo-active {
    background-color: rgba(0, 122, 255, 0.14);
    border-color: rgba(0, 122, 255, 0.42);
    color: #007AFF;
}

scale.aero-slider trough {
    background-color: rgba(0, 0, 0, 0.10);
}

.aero-pill-blue {
    background-color: rgba(0, 122, 255, 0.12);
    color: #007AFF;
}

.aero-pill-green {
    background-color: rgba(52, 199, 89, 0.14);
    color: #248A3D;
}

.aero-pill-orange {
    background-color: rgba(255, 149, 0, 0.15);
    color: #C96A00;
}

.aero-pill-red {
    background-color: rgba(255, 59, 48, 0.14);
    color: #D70015;
}

.aero-info-banner {
    background-color: rgba(0, 122, 255, 0.08);
    border: 1px solid rgba(0, 122, 255, 0.22);
    color: #0055B3;
}

.aero-sidebar-footer {
    background-color: rgba(255, 255, 255, 0.60);
    border: 1px solid rgba(0, 0, 0, 0.06);
}

.aero-paypal-box {
    background-color: #F2F2F7;
    border: 1px solid rgba(0, 0, 0, 0.07);
}

.aero-donate-btn {
    background-color: rgba(255, 45, 85, 0.10);
    border: 1px solid rgba(255, 45, 85, 0.28);
    color: #D70040;
}

.aero-donate-btn:hover {
    background-color: rgba(255, 45, 85, 0.17);
}
"""

<p align="center">
  <img src="assets/icons/org.cachyos.aero-256.png" alt="Aero Fan Control Icon" width="148" height="148" />
</p>

<h1 align="center">Aero — Fan & Thermal Control for CachyOS Linux</h1>

<p align="center">
  <strong>Native fan and thermal controller for laptops & desktops on CachyOS Linux, crafted with an Apple macOS Sequoia / Control Center aesthetic.</strong>
</p>

<p align="center">
  <strong>Language / Idioma:</strong> <a href="README.md">Español</a> · English (current) · <a href="https://ormayjcapote.github.io/aero-fan-control/">🌐 Official Website</a>
</p>

<p align="center">
  <a href="https://github.com/ormayjcapote/aero-fan-control/releases">
    <img src="https://img.shields.io/github/downloads/ormayjcapote/aero-fan-control/total?style=for-the-badge&label=Downloads&color=0A84FF" alt="Total Downloads" />
  </a>
  <a href="https://github.com/ormayjcapote/aero-fan-control/stargazers">
    <img src="https://img.shields.io/github/stars/ormayjcapote/aero-fan-control?style=for-the-badge&label=Stars&color=FF9F0A" alt="GitHub Stars" />
  </a>
  <a href="https://github.com/ormayjcapote/aero-fan-control/releases/latest">
    <img src="https://img.shields.io/github/v/release/ormayjcapote/aero-fan-control?style=for-the-badge&label=Release&color=30D158" alt="Latest Release" />
  </a>
  <a href="https://github.com/ormayjcapote/aero-fan-control/actions/workflows/ci.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/ormayjcapote/aero-fan-control/ci.yml?style=for-the-badge&label=CI" alt="CI Status" />
  </a>
  <img src="https://img.shields.io/badge/CachyOS-Arch%20Linux-0A84FF?style=for-the-badge&logo=archlinux&logoColor=white" alt="CachyOS Linux" />
  <img src="https://img.shields.io/badge/Languages-EN%20%7C%20ES-5AC8FA?style=for-the-badge" alt="English and Spanish" />
  <a href="https://www.paypal.com/donate/?business=ormayjcapote%40gmail.com&currency_code=USD&item_name=Donation+to+Aero+Fan+Control+for+CachyOS+Linux">
    <img src="https://img.shields.io/badge/PayPal-Support%20the%20Developer-0070BA?style=for-the-badge&logo=paypal&logoColor=white" alt="Donate with PayPal" />
  </a>
</p>

---

## Screenshots

### English Interface (Live `EN / ES` Switch)
<p align="center">
  <img src="docs/images/aero-english-mode.png" alt="Aero in English Mode" width="100%" />
</p>

### Dark Mode (macOS Sequoia)
<p align="center">
  <img src="docs/images/aero-dark-mode.png" alt="Aero Dark Mode" width="100%" />
</p>

### Light Mode (Apple Alabaster)
<p align="center">
  <img src="docs/images/aero-light-mode.png" alt="Aero Light Mode" width="100%" />
</p>

### Real-Time Thermal Sensors (Bento Grid + Sparklines)
<p align="center">
  <img src="docs/images/aero-sensors-bento.png" alt="Real-time thermal sensors with sparklines" width="100%" />
</p>

### Developer Support via PayPal
<p align="center">
  <img src="docs/images/aero-donate-paypal.png" alt="PayPal donation modal" width="420" />
</p>

---

## Key Features

- **Native Bilingual UI (English & Spanish)**:
  - Auto-detects your system locale (`LANG` / `LC_ALL`) on first launch.
  - Instant **ES / EN** pill toggle right in the header bar to switch the entire live interface without restarting.
- **Authentic Apple Visual Aesthetic (GTK4 + Libadwaita + Cairo)**:
  - Live-switchable **macOS Dark** and **macOS Light** themes.
  - **Apple-style macOS squircle icon** (brushed anodized aluminum, recessed sapphire chamber, 9-blade metallic turbine, luminous Apple Blue ring) in scalable SVG and PNG (`32px`–`512px`).
  - **60 FPS animated turbine gauge** rotating proportionally to live fan RPM.
  - **Segmented thermal profile control**: `Auto`, `Silent`, `Balanced`, `Performance`, and `Max` (100% Turbo).
  - **Control Center manual PWM slider** with non-blocking asynchronous hardware writes.
  - **Interactive smart thermal curve editor**: draggable control nodes, presets (*Quiet*, *Balanced*, *Performance*), configurable hysteresis (`2°C` / `3°C` / `5°C`), and automatic emergency thermal override (`≥ 88°C → 100%`).
  - **Real-time Bento sensor cards** with live sparklines (CPU Package, CPU Cores, GPU, NVMe SSD, ACPI).
- **Universal Linux / CachyOS Hardware Support**:
  - Auto-discovers `/sys/class/hwmon/hwmon*` (desktop `nct6775`/`it87`, `amdgpu`, `coretemp`, `k10temp`, `nvme`, `acpitz`), Linux ACPI `/sys/firmware/acpi/platform_profile`, and `asus-nb-wmi` (`throttle_thermal_policy` + `pwm1_enable`).
  - **Simulation Mode (`--demo`)**: test 3 interactive virtual PWM fans and dynamic thermal physics without root privileges.
- **Secure by Design (Non-Root GUI)**:
  - Privileged `sysfs` writes go through `pkexec` + [`scripts/aero-helper`](scripts/aero-helper) with a strict path/value allowlist and Polkit (`auth_admin_keep`) policy.

---

## Requirements on CachyOS / Arch Linux

```bash
sudo pacman -S python python-gobject python-cairo gtk4 libadwaita polkit
```

---

## Installation

### Option 1: Prebuilt CachyOS / Arch Package (1-line, recommended)

```bash
curl -LO https://github.com/ormayjcapote/aero-fan-control/releases/latest/download/aero-fan-control-any.pkg.tar.zst
sudo pacman -U aero-fan-control-any.pkg.tar.zst
```

### Option 2: Quick Installer from Source

```bash
git clone https://github.com/ormayjcapote/aero-fan-control.git
cd aero-fan-control
chmod +x aero-fan-control install.sh scripts/aero-helper

./install.sh            # User install (launcher + desktop entry + Apple icons)
./install.sh --system   # Optional: system-wide Polkit policy
```

### Option 3: Build Locally with `PKGBUILD`

```bash
cd packaging
makepkg -si
```

---

## Usage

```bash
aero-fan-control                # Real hardware (auto locale)
aero-fan-control --lang en      # Launch in English
aero-fan-control --lang es      # Launch in Spanish
aero-fan-control --demo         # Interactive Simulation Mode
```

### Optional Background Service (`systemd`)

```bash
sudo systemctl enable --now aero-daemon.service
```

---

## Automated Tests

```bash
python3 -m unittest discover -s tests -v
```

---

## Support the Developer

If **Aero** helps keep your CachyOS laptop or PC cool and quiet, you can support its development via **PayPal**:

- **PayPal Email**: `ormayjcapote@gmail.com`
- **Direct Link**: [Donate with PayPal](https://www.paypal.com/donate/?business=ormayjcapote%40gmail.com&currency_code=USD&item_name=Donation+to+Aero+Fan+Control+for+CachyOS+Linux)
- Also accessible anytime via the **♥ Donate** button inside the app.

---

## License

Released under the [MIT License](LICENSE).

<p align="center">
  <img src="assets/icons/org.cachyos.aero-256.png" alt="Aero Fan Control Icon" width="148" height="148" />
</p>

<h1 align="center">Aero — Control de Ventiladores para CachyOS Linux</h1>

<p align="center">
  <strong>Control térmico y de ventiladores para laptops y PCs en CachyOS Linux, diseñado con estética visual Apple macOS Sequoia / Control Center.</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/CachyOS-Arch%20Linux-0A84FF?style=for-the-badge&logo=archlinux&logoColor=white" alt="CachyOS Linux" />
  <img src="https://img.shields.io/badge/GTK4%20%2B%20Libadwaita-Native-30D158?style=for-the-badge&logo=gnome&logoColor=white" alt="GTK4 Libadwaita" />
  <img src="https://img.shields.io/badge/Versi%C3%B3n-1.1.0-5AC8FA?style=for-the-badge" alt="Version 1.1.0" />
  <img src="https://img.shields.io/badge/Licencia-MIT-8E8E93?style=for-the-badge" alt="MIT License" />
  <a href="https://www.paypal.com/donate/?business=ormayjcapote%40gmail.com&currency_code=USD&item_name=Donaci%C3%B3n+a+Aero+Fan+Control+para+CachyOS+Linux">
    <img src="https://img.shields.io/badge/PayPal-Apoyar%20al%20desarrollador-0070BA?style=for-the-badge&logo=paypal&logoColor=white" alt="Donar con PayPal" />
  </a>
</p>

---

## Capturas de pantalla

### Modo Oscuro (macOS Sequoia)
<p align="center">
  <img src="docs/images/aero-dark-mode.png" alt="Aero en Modo Oscuro" width="100%" />
</p>

### Modo Claro (Apple Alabaster)
<p align="center">
  <img src="docs/images/aero-light-mode.png" alt="Aero en Modo Claro" width="100%" />
</p>

### Sensores térmicos en tiempo real (Bento Grid + Sparklines)
<p align="center">
  <img src="docs/images/aero-sensors-bento.png" alt="Sensores térmicos en tiempo real con Sparklines" width="100%" />
</p>

### Apoyo al desarrollador vía PayPal
<p align="center">
  <img src="docs/images/aero-donate-paypal.png" alt="Modal de donación por PayPal" width="420" />
</p>

---

## Características principales

- **Estética Apple nativa (GTK4 + Libadwaita + Cairo)**:
  - Temas **macOS Oscuro** y **macOS Claro** intercambiables al instante desde la barra superior.
  - **Ícono squircle estilo Apple** (aluminio cepillado, cámara de zafiro empotrada, turbina metálica de 9 aspas y halo azul Apple) en SVG escalable y PNG (`32px` a `512px`).
  - **Turbina animada a 60 FPS** cuya velocidad angular refleja las RPM reales del ventilador y cambia de acento cromático según carga o emergencia térmica.
  - **Control segmentado de perfiles**: `Auto`, `Silencio`, `Equilibrado`, `Rendimiento` y `Máximo` (Turbo 100%).
  - **Deslizador manual PWM** estilo Control Center de Apple con aplicación asíncrona sin bloquear la interfaz.
  - **Editor interactivo de curva térmica**: arrastra los nodos directamente sobre la gráfica, selecciona el sensor fuente, elige presets (*Silenciosa*, *Equilibrada*, *Rendimiento*), configura la histéresis (`2°C` / `3°C` / `5°C`) y cuenta con protección automática de emergencia (`≥ 88°C → 100%`).
  - **Tarjetas Bento de sensores** con gráficas *sparkline* en tiempo real (CPU Paquete, CPU Núcleos, GPU, SSD NVMe, ACPI).
- **Compatibilidad universal Linux / CachyOS**:
  - Detección automática de `/sys/class/hwmon/hwmon*` (placas de escritorio `nct6775`/`it87`, GPUs `amdgpu`, `coretemp`, `k10temp`, `nvme`, `acpitz`).
  - Soporte nativo para perfiles térmicos ACPI (`/sys/firmware/acpi/platform_profile`) y laptops ASUS (`asus-nb-wmi` `throttle_thermal_policy` + `pwm1_enable`).
  - **Modo Simulación (`--demo`)**: prueba 3 ventiladores PWM virtuales y física térmica dinámica sin necesitar permisos root.
- **Seguridad sin ejecutar la GUI como root**:
  - Escritura privilegiada aislada mediante `pkexec` + [`scripts/aero-helper`](scripts/aero-helper) con **lista blanca estricta** de rutas `sysfs` y política Polkit (`auth_admin_keep`).

---

## Requisitos en CachyOS / Arch Linux

```bash
sudo pacman -S python python-gobject python-cairo gtk4 libadwaita polkit
```

*(Opcional: `lm_sensors` para ampliar la detección de chips `hwmon` en placas de escritorio).*

---

## Instalación

### Opción 1: Instalador rápido (recomendado)

```bash
git clone https://github.com/ormayjcapote/aero-fan-control.git
cd aero-fan-control
chmod +x aero-fan-control install.sh scripts/aero-helper

# Instala lanzador, acceso directo e íconos Apple en tu usuario
./install.sh

# Opcional: instala la política Polkit a nivel de sistema (auth_admin_keep)
./install.sh --system
```

### Opción 2: Paquete nativo de CachyOS / Arch (`PKGBUILD`)

```bash
cd packaging
makepkg -si
```

---

## Uso

```bash
aero-fan-control          # Modo Hardware Real (CachyOS)
aero-fan-control --demo   # Modo Simulación interactivo (3 ventiladores PWM)
```

### Modo demonio opcional (`systemd`)

Para aplicar tu curva térmica guardada automáticamente al iniciar CachyOS:

```bash
sudo systemctl enable --now aero-daemon.service
```

---

## Estructura del proyecto

```text
aero-fan-control/
├── aero/
│   ├── __init__.py       # Metadatos v1.1.0 y generador de enlace PayPal
│   ├── app.py            # Ciclo de vida GTK4/Libadwaita y modo --daemon
│   ├── config.py         # Persistencia JSON y presets de curvas térmicas
│   ├── curve.py          # Interpolación, histéresis y protección de emergencia
│   ├── hardware.py       # Backend Linux hwmon/ACPI/asus-nb-wmi + Simulador PWM
│   ├── styles.py         # Temas CSS estilo Apple (Oscuro y Claro)
│   └── widgets.py        # Turbina 60 FPS, Editor de Curva y Sparklines (Cairo)
├── assets/icons/         # Ícono squircle Apple en SVG y PNG (32–512px)
├── docs/images/          # Capturas reales de la aplicación
├── packaging/            # PKGBUILD, .desktop, política Polkit y servicio systemd
├── scripts/              # aero-helper (lista blanca sysfs) y build_icons.py
├── tests/                # Pruebas unitarias y de seguridad
└── install.sh            # Instalador para CachyOS
```

---

## Pruebas automatizadas

```bash
python3 -m unittest discover -s tests -v
```

---

## Apoyar al desarrollador

Si **Aero** te ayuda a mantener tu laptop o PC en CachyOS fresco y silencioso, puedes apoyar su desarrollo mediante **PayPal**:

- **Correo PayPal**: `ormayjcapote@gmail.com`
- **Enlace directo**: [Donar con PayPal](https://www.paypal.com/donate/?business=ormayjcapote%40gmail.com&currency_code=USD&item_name=Donaci%C3%B3n+a+Aero+Fan+Control+para+CachyOS+Linux)
- También disponible directamente desde el botón **♥ Donar** dentro de la aplicación.

---

## Licencia

Distribuido bajo la licencia [MIT](LICENSE).

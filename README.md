<p align="center">
  <img src="assets/icons/org.cachyos.aero-256.png" alt="Aero Fan Control Icon" width="148" height="148" />
</p>

<h1 align="center">Aero — Control de Ventiladores para CachyOS Linux</h1>

<p align="center">
  <strong>Control térmico y de ventiladores para laptops y PCs en CachyOS Linux, diseñado con estética visual Apple macOS Sequoia / Control Center.</strong>
</p>

<p align="center">
  <strong>Idioma / Language:</strong> Español (actual) · <a href="README.en.md">English</a> · <a href="https://ormayjcapote.github.io/aero-fan-control/">🌐 Web Oficial</a>
</p>

<p align="center">
  <a href="https://github.com/ormayjcapote/aero-fan-control/releases">
    <img src="https://img.shields.io/github/downloads/ormayjcapote/aero-fan-control/total?style=for-the-badge&label=Descargas&color=0A84FF" alt="Total Downloads" />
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
  <img src="https://img.shields.io/badge/Idiomas-ES%20%7C%20EN-5AC8FA?style=for-the-badge" alt="Spanish and English" />
  <a href="https://www.paypal.com/donate/?business=ormayjcapote%40gmail.com&currency_code=USD&item_name=Donaci%C3%B3n+a+Aero+Fan+Control+para+CachyOS+Linux">
    <img src="https://img.shields.io/badge/PayPal-Apoyar%20al%20desarrollador-0070BA?style=for-the-badge&logo=paypal&logoColor=white" alt="Donar con PayPal" />
  </a>
</p>

---

## Capturas de pantalla

### Modo Oscuro (Español)
<p align="center">
  <img src="docs/images/aero-dark-mode.png" alt="Aero en Modo Oscuro (Español)" width="100%" />
</p>

### Interfaz en Inglés (Cambio en vivo `ES / EN`)
<p align="center">
  <img src="docs/images/aero-english-mode.png" alt="Aero in English Mode" width="100%" />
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

- **Bilingüe nativo (Español e Inglés)**:
  - Detecta automáticamente el idioma del sistema (`LANG` / `LC_ALL`).
  - Botón **EN / ES** en la barra superior para cambiar toda la aplicación al instante sin reiniciar (etiquetas, perfiles, sensores, curvas y ventana de PayPal).
- **Estética Apple nativa (GTK4 + Libadwaita + Cairo)**:
  - Temas **macOS Oscuro** y **macOS Claro** intercambiables en vivo.
  - **Ícono squircle estilo Apple** (aluminio cepillado, cámara de zafiro empotrada, turbina metálica de 9 aspas y halo azul Apple) en SVG escalable y PNG (`32px` a `512px`).
  - **Turbina animada a 60 FPS** cuya velocidad angular refleja las RPM reales del ventilador.
  - **Control segmentado de perfiles**: `Auto`, `Silencio`, `Equilibrado`, `Rendimiento` y `Máximo` (Turbo 100%).
  - **Deslizador manual PWM** estilo Control Center de Apple con aplicación asíncrona.
  - **Editor interactivo de curva térmica**: nodos arrastrables, presets (*Silenciosa*, *Equilibrada*, *Rendimiento*), histéresis (`2°C` / `3°C` / `5°C`) y protección térmica automática (`≥ 88°C → 100%`).
  - **Tarjetas Bento de sensores** con gráficas *sparkline* en tiempo real (CPU Paquete, CPU Núcleos, GPU, SSD NVMe, ACPI).
- **Compatibilidad universal Linux / CachyOS**:
  - Detección automática de `/sys/class/hwmon/hwmon*`, `/sys/firmware/acpi/platform_profile` y `asus-nb-wmi` (`throttle_thermal_policy` + `pwm1_enable`).
  - **Modo Simulación (`--demo`)**: prueba 3 ventiladores PWM virtuales sin necesitar permisos root.
- **Seguridad sin ejecutar la GUI como root**:
  - Escritura privilegiada aislada mediante `pkexec` + [`scripts/aero-helper`](scripts/aero-helper) con lista blanca estricta de rutas `sysfs` y política Polkit (`auth_admin_keep`).

---

## Requisitos en CachyOS / Arch Linux

```bash
sudo pacman -S python python-gobject python-cairo gtk4 libadwaita polkit
```

---

## Instalación

### Opción 1: Paquete precompilado para CachyOS / Arch (1 comando, recomendado)

```bash
curl -LO https://github.com/ormayjcapote/aero-fan-control/releases/latest/download/aero-fan-control-any.pkg.tar.zst
sudo pacman -U aero-fan-control-any.pkg.tar.zst
```

### Opción 2: Instalador rápido desde código fuente

```bash
git clone https://github.com/ormayjcapote/aero-fan-control.git
cd aero-fan-control
chmod +x aero-fan-control install.sh scripts/aero-helper

./install.sh            # Instalación en tu usuario (menú + íconos Apple)
./install.sh --system   # Opcional: instala política Polkit del sistema
```

### Opción 3: Compilar localmente con `PKGBUILD`

```bash
cd packaging
makepkg -si
```

---

## Uso

```bash
aero-fan-control                # Hardware real (idioma automático)
aero-fan-control --lang es      # Iniciar en Español
aero-fan-control --lang en      # Iniciar en Inglés
aero-fan-control --demo         # Modo Simulación interactivo
```

### Servicio opcional (`systemd`)

```bash
sudo systemctl enable --now aero-daemon.service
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
- También disponible desde el botón **♥ Donar** dentro de la aplicación.

---

## Licencia

Distribuido bajo la licencia [MIT](LICENSE).

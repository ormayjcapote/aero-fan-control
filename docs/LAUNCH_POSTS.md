# Kit de Lanzamiento / Community Launch Posts for Aero

Copia y pega estas publicaciones adaptadas para dar a conocer **Aero** en las comunidades de CachyOS, Arch y Linux (puedes adjuntar `docs/images/social-preview.png` y `docs/images/aero-dark-mode.png`!).

---

## 1. Reddit — `r/cachyos` / `r/linux` / `r/archlinux` (English)

**Title:**
`I built Aero — a native GTK4/Libadwaita fan & thermal controller for CachyOS with Apple macOS aesthetics (60 FPS turbine, smart curves, ES/EN)`

**Body:**
```markdown
Hey everyone!

I wanted a lightweight, native Linux fan & thermal control utility for CachyOS that actually feels as polished as macOS utilities like Macs Fan Control / iStat Menus — without Electron overhead.

So I built **Aero** (MIT licensed, GTK4 + Libadwaita + Cairo):

- **60 FPS Cairo animated turbine gauge** rotating smoothly with real RPM
- **Interactive thermal fan curve editor** with draggable nodes, presets (Quiet / Balanced / Performance), hysteresis, and automatic emergency thermal override (`≥ 88°C → 100%`)
- **Real-time Bento thermal sensor cards** with live sparklines (CPU, GPU, NVMe, ACPI)
- **Live Dark & Light themes** + **instant English / Spanish switcher**
- **Universal Linux support**: `/sys/class/hwmon` PWM controllers (`nct6775`, `it87`, `amdgpu`), ACPI `platform_profile`, and `asus-nb-wmi` laptops — plus a `--demo` simulation mode to try it without root
- **Non-root GUI security**: privileged writes go through `pkexec` + a strictly allowlisted `aero-helper` + Polkit policy

**Website & Screenshots:** https://ormayjcapote.github.io/aero-fan-control/
**GitHub & PKGBUILD:** https://github.com/ormayjcapote/aero-fan-control

Feedback and laptop/motherboard `hwmon` reports are super welcome!
```

---

## 2. Foro de CachyOS (`discuss.cachyos.org`) & Discord de CachyOS (Español / Bilingüe)

**Título:**
`[App] Aero v1.2.1 — Control de ventiladores y curvas térmicas con estética Apple para CachyOS (GTK4 + Libadwaita)`

**Cuerpo:**
```markdown
Hola comunidad de CachyOS 👋

Comparto **Aero**, una aplicación open-source (MIT) hecha en GTK4 + Libadwaita + Cairo para controlar ventiladores y monitorear temperaturas en laptops y PCs con CachyOS:

- Estética macOS Sequoia (Modo Oscuro y Claro) e ícono squircle nativo
- Turbina animada a 60 FPS + perfiles segmentados (`Auto`, `Silencio`, `Equilibrado`, `Rendimiento`, `Máximo`)
- Editor interactivo de curvas térmicas con histéresis y protección de emergencia (`≥ 88°C → 100%`)
- Idiomas **Español e Inglés** intercambiables en vivo
- Incluye `PKGBUILD` listo para CachyOS/Arch, servicio `systemd` y política Polkit segura (sin ejecutar la GUI como root)

🌐 Web oficial: https://ormayjcapote.github.io/aero-fan-control/
📦 GitHub: https://github.com/ormayjcapote/aero-fan-control

¡Cualquier comentario o reporte de sensores de sus laptops/placas es más que bienvenido!
```

---

## 3. X / Twitter / Mastodon / LinkedIn

```text
Acabo de lanzar Aero v1.2.1 🚀 — una app nativa (GTK4 + Libadwaita) para controlar ventiladores y curvas térmicas en #CachyOS y #ArchLinux con estética estilo Apple.

✨ Turbina 60 FPS + curvas arrastrables
🌓 Modo Oscuro/Claro + 🇪🇸/🇺🇸 en vivo
🔒 Sin GUI como root (Polkit + allowlist)

🌐 https://ormayjcapote.github.io/aero-fan-control/
📦 https://github.com/ormayjcapote/aero-fan-control

#Linux #OpenSource #GTK4
```

#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
APP_ID="org.cachyos.aero"

echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Aero — Instalador para CachyOS Linux"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# 1) Instalación en espacio de usuario (lanzador + íconos Apple hicolor)
USER_BIN="${HOME}/.local/bin"
USER_APPS="${HOME}/.local/share/applications"
USER_ICONS="${HOME}/.local/share/icons/hicolor"

mkdir -p "${USER_BIN}" "${USER_APPS}" "${USER_ICONS}/scalable/apps"

cat > "${USER_BIN}/aero-fan-control" << EOF
#!/usr/bin/env bash
export PYTHONPATH="${ROOT_DIR}:\${PYTHONPATH:-}"
exec /usr/bin/python3 -m aero "\$@"
EOF
chmod +x "${USER_BIN}/aero-fan-control"

cp "${ROOT_DIR}/assets/icons/${APP_ID}.svg" "${USER_ICONS}/scalable/apps/${APP_ID}.svg"
for sz in 32 48 64 128 256 512; do
  mkdir -p "${USER_ICONS}/${sz}x${sz}/apps"
  cp "${ROOT_DIR}/assets/icons/${APP_ID}-${sz}.png" "${USER_ICONS}/${sz}x${sz}/apps/${APP_ID}.png"
done

sed "s|^Exec=.*|Exec=${USER_BIN}/aero-fan-control|" \
  "${ROOT_DIR}/packaging/${APP_ID}.desktop" > "${USER_APPS}/${APP_ID}.desktop"

if command -v gtk-update-icon-cache >/dev/null 2>&1; then
  gtk-update-icon-cache -f -t "${USER_ICONS}" >/dev/null 2>&1 || true
fi

echo "✓ Aplicación, ícono estilo Apple y acceso directo instalados en tu usuario."
echo "  Ejecuta: ${USER_BIN}/aero-fan-control"

# 2) Instalación opcional de helper Polkit a nivel de sistema
if [[ "${1:-}" == "--system" ]]; then
  echo "→ Instalando aero-helper y política Polkit (requiere sudo)..."
  sudo install -Dm755 "${ROOT_DIR}/scripts/aero-helper" /usr/lib/aero-fan-control/aero-helper
  sudo install -Dm644 "${ROOT_DIR}/packaging/${APP_ID}.policy" /usr/share/polkit-1/actions/${APP_ID}.policy
  echo "✓ Control privilegiado Polkit instalado en /usr/lib/aero-fan-control/aero-helper"
else
  echo ""
  echo "Tip: Para habilitar la política Polkit sin repetir contraseña en cada ajuste:"
  echo "  ./install.sh --system"
  echo "O construye un paquete nativo de CachyOS / Arch con:"
  echo "  cd packaging && makepkg -si"
fi

#!/bin/sh
# Recria o atalho e o bit de execução. Não instala pacotes.
#   sed -i 's/\r$//' consertar_atalho.sh && sh consertar_atalho.sh

set -e
ROOT="$(CDPATH= cd -- "$(dirname "$0")" && pwd)"
cd "$ROOT"

find "$ROOT" -maxdepth 1 -type f \( -name '*.sh' -o -name '*.desktop' \) -print0 \
  | xargs -0 sed -i 's/\r$//' 2>/dev/null || true

chmod +x "$ROOT/run_tvbox.sh" "$ROOT/consertar_atalho.sh" 2>/dev/null || true
chmod +x "$ROOT/run.sh" "$ROOT/instalar_tvbox.sh" 2>/dev/null || true

ICON="$ROOT/assets/art/letraria_icon.png"
if [ ! -f "$ICON" ]; then
  ICON="$ROOT/assets/art/letraria_icon.jpg"
fi
if [ ! -f "$ICON" ]; then
  ICON=
fi

if [ -d "$HOME/Área de trabalho" ]; then
  DESKTOP="$HOME/Área de trabalho"
elif [ -d "$HOME/Desktop" ]; then
  DESKTOP="$HOME/Desktop"
else
  DESKTOP="$HOME/Área de trabalho"
  mkdir -p "$DESKTOP"
fi

mkdir -p "$HOME/.local/share/applications"
mkdir -p "$HOME/.local/share/icons/hicolor/256x256/apps"
if [ -n "$ICON" ]; then
  cp "$ICON" "$HOME/.local/share/icons/hicolor/256x256/apps/letraria.png"
fi

DESKTOP_FILE="$DESKTOP/Letraria.desktop"
MENU_FILE="$HOME/.local/share/applications/letraria.desktop"

cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Version=1.0
Type=Application
Name=Letraria
Comment=Vale das Descobertas — jogue com as letras
Exec=/bin/sh $ROOT/run_tvbox.sh
Path=$ROOT
Icon=${ICON:-letraria}
Terminal=false
StartupNotify=true
Categories=Education;Game;
EOF

sed -i 's/\r$//' "$DESKTOP_FILE"
cp "$DESKTOP_FILE" "$MENU_FILE"
chmod +x "$DESKTOP_FILE" "$MENU_FILE" "$ROOT/run_tvbox.sh"

if command -v gio >/dev/null 2>&1; then
  gio set "$DESKTOP_FILE" metadata::trusted true 2>/dev/null || true
  gio set "$DESKTOP_FILE" metadata::xfce-exe-checksum "$(sha256sum "$DESKTOP_FILE" | awk '{print $1}')" 2>/dev/null || true
fi

echo
echo "Script:   $(ls -l "$ROOT/run_tvbox.sh")"
echo "Atalho:   $DESKTOP_FILE"
echo "Agora dê dois cliques no ícone Letraria."
echo "Se o XFCE perguntar, escolha Permitir iniciar / Allow Launching."
echo "Não rode o jogo por este SSH: teste na TV, no ícone."

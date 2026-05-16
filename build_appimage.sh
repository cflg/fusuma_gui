#!/bin/bash
set -e

echo "1. Construyendo el binario base con PyInstaller..."
bash build.sh

echo "2. Preparando estructura AppDir..."
rm -rf AppDir
mkdir -p AppDir/usr/bin
cp -r dist/fusuma-config/* AppDir/usr/bin/

echo "3. Creando archivo .desktop..."
cat > AppDir/fusuma-config.desktop << 'EOF'
[Desktop Entry]
Name=Fusuma Config
Comment=GUI Configuration for Fusuma Multitouch Gestures
Exec=fusuma-config
Icon=fusuma-config
Type=Application
Categories=Utility;Settings;System;
EOF

echo "4. Copiando el icono desde assets..."
cp assets/fusuma.png AppDir/fusuma-config.png
cp assets/fusuma.png AppDir/.DirIcon

echo "5. Creando archivo AppRun..."
cat > AppDir/AppRun << 'EOF'
#!/bin/bash
HERE="$(dirname "$(readlink -f "${0}")")"
export PATH="${HERE}/usr/bin:${PATH}"
exec "${HERE}/usr/bin/fusuma-config" "$@"
EOF
chmod +x AppDir/AppRun

echo "6. Descargando appimagetool si no está en el sistema..."
if ! command -v appimagetool &> /dev/null; then
    if [ ! -f ./appimagetool-x86_64.AppImage ]; then
        echo "Descargando appimagetool desde GitHub..."
        wget -q -O appimagetool-x86_64.AppImage https://github.com/AppImage/AppImageKit/releases/download/continuous/appimagetool-x86_64.AppImage
        chmod +x appimagetool-x86_64.AppImage
    fi
    APPIMAGE_TOOL="./appimagetool-x86_64.AppImage"
else
    APPIMAGE_TOOL="appimagetool"
fi

echo "7. Empaquetando en formato AppImage..."
# Hacemos el build. Exportar ARCH=x86_64 es requerido por appimagetool a veces
ARCH=x86_64 $APPIMAGE_TOOL AppDir FusumaConfig-x86_64.AppImage

echo ""
echo "✅ ¡Construcción exitosa!"
echo "Tu archivo AppImage listo para distribuir es: FusumaConfig-x86_64.AppImage"

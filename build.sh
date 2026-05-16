#!/bin/bash
set -e

echo "Iniciando compilación con PyInstaller..."

pyinstaller --name "fusuma-config" \
            --windowed \
            --icon "assets/fusuma.png" \
            --add-data "locales:locales" \
            --add-data "assets:assets" \
            widget.py

echo "Compilación finalizada. El binario se encuentra en la carpeta dist/"

# Fusuma Config (GUI) 🖱️

Fusuma Config is a highly polished, native desktop application for Linux that provides a visual interface for managing [Fusuma](https://github.com/iberianpig/fusuma) touchpad gestures. No more writing complex YAML by hand—manage your swipes, pinches, multi-document contexts, and systemd services directly from a modern UI.

![Fusuma Logo](assets/fusuma-banner.gif)

## Quick Start

### Option 1: Use the standalone executable (Recommended)
You don't need Python installed to run the app.
1. Download the latest release from the Releases tab (or compile it yourself using `./build.sh`).
2. Run the executable:
   ```bash
   ./fusuma-config
   ```
3. **Smart Bootstrap**: If you don't have Fusuma installed, the app will automatically detect your Linux distribution (Ubuntu/Debian, Arch, Fedora, openSUSE) and install all required dependencies (Ruby, xdotool, libinput) and the Fusuma gem with a single click.

### Option 2: Run from source
1. Clone the repository.
2. Install requirements:
   ```bash
   pip install -r requirements.txt
   ```
   *(Requires PySide6 and PyYAML).*
3. Run the app:
   ```bash
   python3 widget.py
   ```

## Features

| Feature | Description |
|---------|-------------|
| **Visual Editor** | Manage gestures (swipe, pinch, rotate, hold) and static actions (taps, keypresses) visually. |
| **Full Plugins Support** | Native UI for all official plugins (`wmctrl`, `sendkey`, `appmatcher`, `tap`, `keypress`). |
| **Advanced Lifecycle** | Configure precise `begin`, `update`, and `end` events for continuous gestures. |
| **Multi-document YAML** | Support for advanced configurations like Appmatcher (app-specific contexts). |
| **Systemd Integration** | Monitor and restart the `fusuma.service` daemon directly from the UI. |
| **Plugin Manager** | Install, configure, and uninstall Fusuma plugins with a single click. |
| **I18n Localization** | Fully translated into English (`en`), Spanish (`es`), and Japanese (`ja`). |
| **Desktop Integration** | Generate a `.desktop` shortcut instantly to launch from your system menu. |
| **Udev Security Hardening** | Zero-keylogging architecture. Protects input devices by automatically applying granular `uaccess` rules instead of relying on the vulnerable global `input` group. |

## Screenshots

<details>
<summary>Click to view screenshots</summary>

![Gestures](assets/screen-1.png)
![Global Settings](assets/screen-2.png)
![Plugins](assets/screen-3.png)
![Systemd](assets/screen-4.png)
![Context/AppMatcher](assets/screen-5.png)

</details>

## Documentation & Architecture

Fusuma Config is built with **Python 3** and **PySide6** following a strict, clean MVC architecture.

### Project Structure
- `widget.py`: The presentation layer (View/Controller).
- `services/`: Business logic, totally decoupled from the GUI.
  - `config_service.py`: Safely parses and writes multi-document YAML.
  - `diagnostic_service.py`: OS-level detection, `pkexec` bootstrap installer, group validations.
  - `systemd_service.py`: `systemctl --user` daemon control.
  - `i18n_service.py`: Dynamically loads JSON locales using `sys._MEIPASS` mapping for PyInstaller.
- `locales/`: JSON translation files. Adding a new language only requires adding a `<lang>.json` file here.
- `tests/`: Standard `unittest` suite covering the core services logic.

### Building the executable

To package the application into a single binary, you need `pyinstaller`.
Run the automated script:
```bash
./build.sh
```
The resulting binary will be placed in `dist/fusuma-config`.

### Building an AppImage (Recommended)

To create a portable AppImage that runs on any Linux distribution without installing dependencies, run:
```bash
./build_appimage.sh
```
This will compile the app and generate a `FusumaConfig-x86_64.AppImage` file ready for distribution.

## Troubleshooting

- **Touchpad gestures not working:** Fusuma requires specific permissions to read your touchpad hardware. The built-in diagnostics tool will automatically detect your touchpad (parsing `/proc/bus/input/devices`) and offer to apply a secure Udev rule (`TAG+="uaccess"`) using `pkexec`.
- **Keyboard/Keylogging Warnings:** If the app warns you that you are in the `input` group, it means your system is exposed to keyloggers. Let the Fusuma Config app apply the security patch to automatically generate the Udev rule and remove you from this dangerous group. **You must restart your computer** after applying the patch.
- **Service not starting:** Check the "Autostart" tab within the app to read the `systemctl` logs and verify if the `fusuma` gem is available in your PATH.

## Contributing
Pull requests are welcome! If you want to add a new language translation, just copy `locales/en.json` to `locales/<your_lang>.json` and submit a PR. 

---
*Developed with clean architecture and cognitive-doc-design principles.*

import os
import subprocess
import shutil
import tempfile

class DiagnosticService:
    def __init__(self):
        pass

    def is_fusuma_installed(self):
        return shutil.which("fusuma") is not None

    def run_diagnostics(self):
        errors = []
        warnings = []
        
        if not self.is_fusuma_installed():
            errors.append("fusuma_missing")
            
        rule_path = "/etc/udev/rules.d/99-fusuma-touchpad.rules"
        touchpad_name = self.detect_touchpad_name()
        
        rule_ok = False
        if os.path.exists(rule_path) and touchpad_name:
            try:
                with open(rule_path, "r") as f:
                    content = f.read()
                if touchpad_name in content:
                    rule_ok = True
            except Exception:
                pass
                
        if not rule_ok:
            errors.append("udev_missing")
            
        if self._check_group():
            warnings.append("input_group_warning")
            
        return errors, warnings

    def _check_group(self):
        try:
            groups = subprocess.check_output("groups", shell=True).decode('utf-8')
            return "input" in groups.split()
        except Exception:
            return False

    def detect_touchpad_name(self):
        try:
            with open("/proc/bus/input/devices", "r") as f:
                content = f.read()
            
            blocks = content.split("\n\n")
            
            # Pasada 1: Buscar explícitamente "Touchpad"
            for block in blocks:
                if "Touchpad" in block or "touchpad" in block.lower():
                    for line in block.split('\n'):
                        if line.startswith('N: Name='):
                            return line.split('=')[1].strip('"')
            
            # Pasada 2: Buscar fabricantes pero ignorando TrackPoints
            for block in blocks:
                if "Synaptics" in block or "Elan" in block or "Alps" in block:
                    if "TrackPoint" not in block:
                        for line in block.split('\n'):
                            if line.startswith('N: Name='):
                                return line.split('=')[1].strip('"')
        except Exception:
            pass
        return None

    def detect_touchpad_event_node(self):
        try:
            with open("/proc/bus/input/devices", "r") as f:
                content = f.read()
            
            blocks = content.split("\n\n")
            
            def extract_event(block):
                for line in block.split('\n'):
                    if line.startswith('H: Handlers='):
                        for handler in line.split('=')[1].split():
                            if handler.startswith('event'):
                                return f"/dev/input/{handler}"
                return None
            
            for block in blocks:
                if "Touchpad" in block or "touchpad" in block.lower():
                    return extract_event(block)
                    
            for block in blocks:
                if "Synaptics" in block or "Elan" in block or "Alps" in block:
                    if "TrackPoint" not in block:
                        return extract_event(block)
        except Exception:
            pass
        return None

    def install_fusuma_system(self):
        pkg_cmd = ""
        if shutil.which("apt-get"):
            pkg_cmd = "apt-get update && DEBIAN_FRONTEND=noninteractive apt-get install -y ruby libinput-tools xdotool"
        elif shutil.which("pacman"):
            pkg_cmd = "pacman -Sy --noconfirm ruby libinput xdotool"
        elif shutil.which("dnf"):
            pkg_cmd = "dnf install -y ruby libinput xdotool"
        elif shutil.which("zypper"):
            pkg_cmd = "zypper install -y ruby libinput-tools xdotool"
        else:
            return False, "No se detectó un gestor de paquetes soportado (apt, pacman, dnf, zypper)."

        user = os.environ.get("USER", "")
        touchpad_name = self.detect_touchpad_name()
        
        # Build udev rule string
        udev_cmd = ""
        if touchpad_name:
            udev_rule = f'KERNEL=="event[0-9]*", SUBSYSTEM=="input", ATTRS{{name}}=="{touchpad_name}", TAG+="uaccess"'
            udev_cmd = f"""
echo "Configurando regla segura Udev para el Touchpad '{touchpad_name}'..."
echo '{udev_rule}' > /etc/udev/rules.d/99-fusuma-touchpad.rules
udevadm control --reload-rules && udevadm trigger
"""
            event_node = self.detect_touchpad_event_node()
            if event_node and user:
                udev_cmd += f'setfacl -m u:"{user}":rw {event_node} || true\n'
        else:
            udev_cmd = "echo 'No se detectó un Touchpad automáticamente. Se requiere configuración manual.'"

        group_cmd = ""
        if user:
            group_cmd = f"""
if id -nG "{user}" | grep -qw "input"; then
    echo "Eliminando al usuario {user} del grupo inseguro 'input'..."
    gpasswd -d "{user}" input || true
fi
"""

        script_content = f"""#!/bin/bash
set -e

if ! command -v ruby &> /dev/null || ! command -v xdotool &> /dev/null; then
    echo "Instalando dependencias base..."
    {pkg_cmd}
else
    echo "Dependencias base ya instaladas, omitiendo."
fi

if ! command -v fusuma &> /dev/null; then
    echo "Instalando gema de Fusuma..."
    gem install fusuma
else
    echo "Fusuma ya instalado, omitiendo."
fi

{udev_cmd}

{group_cmd}

echo "Instalación y bastionado completados exitosamente."
"""
        try:
            fd, temp_path = tempfile.mkstemp(suffix=".sh")
            with os.fdopen(fd, 'w') as f:
                f.write(script_content)
            os.chmod(temp_path, 0o755)

            cmd = f"pkexec bash {temp_path}"
            
            result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
            os.remove(temp_path)
            
            if result.returncode == 0:
                return True, result.stdout
            else:
                return False, result.stderr
        except Exception as e:
            return False, str(e)

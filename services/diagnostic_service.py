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
        if not self.is_fusuma_installed():
            errors.append("Fusuma no está instalado o no está en tu PATH.")
            
        if not self._check_group():
            errors.append("Tu usuario no pertenece al grupo 'input'. Los gestos no funcionarán sin permisos sudo.")
            
        return errors

    def _check_group(self):
        try:
            groups = subprocess.check_output("groups", shell=True).decode('utf-8')
            return "input" in groups
        except Exception:
            return False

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
        
        script_content = f"""#!/bin/bash
set -e
echo "Instalando dependencias base..."
{pkg_cmd}

echo "Instalando gema de Fusuma..."
gem install fusuma

if [ -n "{user}" ]; then
    echo "Agregando usuario {user} al grupo input..."
    usermod -aG input "{user}" || true
fi

echo "Instalación completada exitosamente."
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

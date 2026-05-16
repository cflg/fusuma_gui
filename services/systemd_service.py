import subprocess
import shutil
from pathlib import Path

class SystemdService:
    def __init__(self):
        self.service_dir = Path.home() / ".config" / "systemd" / "user"
        self.service_file = self.service_dir / "fusuma.service"

    def get_detected_path(self):
        return shutil.which("fusuma") or "/usr/local/bin/fusuma"

    def create_service(self, exec_path):
        if not exec_path:
            raise ValueError("La ruta del ejecutable no puede estar vacía.")

        service_content = f"""[Unit]
Description=Fusuma Touchpad Gestures
After=graphical-session.target

[Service]
Type=simple
ExecStart={exec_path}
Restart=always
RestartSec=3

[Install]
WantedBy=default.target
"""
        self.service_dir.mkdir(parents=True, exist_ok=True)
        with open(self.service_file, "w") as f:
            f.write(service_content)
        return self.service_file

    def enable_and_start(self):
        # Equivalente a: systemctl --user daemon-reload
        subprocess.run(["systemctl", "--user", "daemon-reload"], check=True)
        # Equivalente a: systemctl --user enable --now fusuma.service
        subprocess.run(["systemctl", "--user", "enable", "--now", "fusuma.service"], check=True)

    def stop_and_disable(self):
        subprocess.run(["systemctl", "--user", "disable", "--now", "fusuma.service"], check=True)

    def restart(self):
        subprocess.run(["systemctl", "--user", "restart", "fusuma.service"], check=True)

    def is_active(self):
        try:
            result = subprocess.run(["systemctl", "--user", "is-active", "fusuma.service"], capture_output=True, text=True)
            return result.stdout.strip() == "active"
        except FileNotFoundError:
            return False

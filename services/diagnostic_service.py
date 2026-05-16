import os
import grp
import shutil

class DiagnosticService:
    def run_diagnostics(self):
        errors = []
        if not shutil.which("ruby"):
            errors.append("No se encontró 'ruby'. Es necesario para correr Fusuma. Instalalo con el gestor de paquetes de tu distro.")
            
        if not shutil.which("fusuma") and not shutil.which("fusuma", path="/usr/local/bin"):
            # Double check common gem path if standard which fails
            errors.append("No se encontró 'fusuma'. Instalalo ejecutando 'sudo gem install fusuma'.")
        
        # Check if user is in 'input' group to read touchpad
        try:
            groups = [grp.getgrgid(g).gr_name for g in os.getgroups()]
            if "input" not in groups:
                errors.append("Tu usuario actual no está en el grupo 'input'.\nEjecutá 'sudo gpasswd -a $USER input' y reiniciá tu sesión para que Fusuma pueda leer el touchpad.")
        except Exception:
            pass # Si por alguna razón falla en Windows/Mac (no debería en Linux), pasamos
            
        return errors

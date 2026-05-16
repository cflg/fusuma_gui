import subprocess

class PluginService:
    def is_plugin_installed(self, plugin_name):
        try:
            result = subprocess.run(["gem", "list", "-i", plugin_name], capture_output=True, text=True)
            return "true" in result.stdout.lower()
        except FileNotFoundError:
            return False

    def install_plugin(self, plugin_name):
        try:
            subprocess.run(["pkexec", "gem", "install", plugin_name], check=True)
            return True
        except subprocess.CalledProcessError:
            return False

    # Compatibilidad hacia atrás (usado en la barra superior)
    def is_appmatcher_installed(self):
        return self.is_plugin_installed("fusuma-plugin-appmatcher")

    def install_appmatcher(self):
        return self.install_plugin("fusuma-plugin-appmatcher")

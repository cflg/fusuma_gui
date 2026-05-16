import yaml
from pathlib import Path

class FusumaConfigService:
    def __init__(self):
        self.config_path = Path.home() / ".config" / "fusuma" / "config.yml"

    def exists(self):
        return self.config_path.exists()

    def load(self):
        if not self.exists():
            return [{}]
        with open(self.config_path, 'r') as file:
            docs = list(yaml.safe_load_all(file))
            return docs if docs else [{}]

    def save(self, config_list):
        # Asegurar que el directorio exista por si el usuario lo borró manualmente
        self.config_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.config_path, 'w') as file:
            yaml.dump_all(config_list, file, default_flow_style=False, sort_keys=False, explicit_start=True)

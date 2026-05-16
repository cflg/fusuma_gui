import os
import sys
import json
from pathlib import Path

def get_resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, relative_path)

class I18nService:
    def __init__(self):
        self.config_dir = Path.home() / ".config" / "fusuma"
        self.config_file = self.config_dir / "gui_config.json"
        
        self.locales_dir = Path(get_resource_path("locales"))
        self.current_lang = "es"
        self.translations = {}
        
        self.load_config()
        self.load_translations()
        
    def load_config(self):
        if self.config_file.exists():
            try:
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    self.current_lang = data.get('lang', 'es')
            except:
                pass

    def save_config(self, lang):
        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.current_lang = lang
        with open(self.config_file, 'w', encoding='utf-8') as f:
            json.dump({'lang': lang}, f)
            
    def load_translations(self):
        lang_file = self.locales_dir / f"{self.current_lang}.json"
        if lang_file.exists():
            with open(lang_file, 'r', encoding='utf-8') as f:
                self.translations = json.load(f)
        else:
            self.translations = {}

    def get_available_languages(self):
        if not self.locales_dir.exists():
            return ["es"]
        
        langs = []
        for file in os.listdir(self.locales_dir):
            if file.endswith(".json"):
                langs.append(file.replace(".json", ""))
        return sorted(langs)

    def t(self, key, **kwargs):
        text = self.translations.get(key, key)
        if kwargs:
            try:
                return text.format(**kwargs)
            except KeyError:
                return text
        return text

# Global instance for easy access
_i18n = I18nService()

def t(key, **kwargs):
    return _i18n.t(key, **kwargs)

def get_i18n_service():
    return _i18n

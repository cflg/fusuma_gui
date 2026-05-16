import unittest
import os
import json
import tempfile
from pathlib import Path
from unittest.mock import patch

# Adjust sys.path to allow importing services
import sys
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.i18n_service import I18nService
from services.config_service import FusumaConfigService
from services.diagnostic_service import DiagnosticService

class TestServices(unittest.TestCase):

    def setUp(self):
        self.test_dir = tempfile.TemporaryDirectory()
        self.patcher = patch('pathlib.Path.home', return_value=Path(self.test_dir.name))
        self.mock_home = self.patcher.start()
        
    def tearDown(self):
        self.patcher.stop()
        self.test_dir.cleanup()

    def test_i18n_service(self):
        i18n = I18nService()
        
        self.assertEqual(i18n.current_lang, "es")
        
        # Test translation fallback
        self.assertNotEqual(i18n.t("app_title"), "app_title")
        self.assertEqual(i18n.t("app_title"), "Fusuma UI - Editor Avanzado")
        
        # Test saving and loading config
        i18n.save_config("en")
        self.assertEqual(i18n.current_lang, "en")
        
        i18n.load_translations()
        self.assertEqual(i18n.t("app_title"), "Fusuma UI - Advanced Editor")
        
        # Test formatting arguments
        self.assertEqual(i18n.t("tab_gestures", fingers=3), "Gestures 3 Fingers")

    def test_config_service(self):
        service = FusumaConfigService()
        # Override dir and file to point to temp dir
        service.config_path = Path(self.test_dir.name) / "fusuma_test" / "config.yml"
        
        data = [
            {"interval": 0.5, "swipe": {3: {"left": {"command": "xdotool key alt+left"}}}},
            {"context": {"application": "Google-chrome"}, "swipe": {3: {"left": {"command": "xdotool key alt+right"}}}}
        ]
        
        # Save yaml with multiple documents
        service.save(data)
        self.assertTrue(service.config_path.exists())
        
        # Load and verify
        loaded = service.load()
        self.assertEqual(len(loaded), 2)
        self.assertEqual(loaded[0]["interval"], 0.5)
        self.assertEqual(loaded[1]["context"]["application"], "Google-chrome")

    def test_diagnostic_service(self):
        diag = DiagnosticService()
        
        # We don't want to mock the system, just verify the methods don't crash
        res = diag.is_fusuma_installed()
        self.assertIn(res, [True, False])
        
        errors = diag.run_diagnostics()
        self.assertIsInstance(errors, list)

if __name__ == '__main__':
    unittest.main()

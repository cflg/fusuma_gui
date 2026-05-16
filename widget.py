import sys
import re
import os
import yaml
from pathlib import Path
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                               QHBoxLayout, QLabel, QLineEdit, QSpinBox, QDoubleSpinBox,
                               QPushButton, QComboBox, QTabWidget, QScrollArea, 
                               QMessageBox, QStackedWidget, QFrame, QFormLayout, QGroupBox, QInputDialog)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon

def get_resource_path(relative_path):
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base_path, relative_path)

from services.config_service import FusumaConfigService
from services.systemd_service import SystemdService
from services.plugin_service import PluginService
from services.i18n_service import t, get_i18n_service
from services.diagnostic_service import DiagnosticService

class PhaseAction(QWidget):
    def __init__(self):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.combo = QComboBox()
        self.combo.addItems([
            t("cmd_custom"),
            t("cmd_sendkey"),
            t("cmd_vol_up"),
            t("cmd_vol_down"),
            t("cmd_play"),
            t("cmd_next"),
            t("cmd_prev"),
            t("action_window")
        ])
        
        self.stacked = QStackedWidget()
        self.line_cmd = QLineEdit()
        self.line_cmd.setPlaceholderText(t("ph_custom"))
        
        self.spin_vol = QSpinBox()
        self.spin_vol.setRange(1, 100)
        self.spin_vol.setSuffix(" %")
        
        self.win_widget = QWidget()
        win_layout = QHBoxLayout(self.win_widget)
        win_layout.setContentsMargins(0,0,0,0)
        self.line_win_name = QLineEdit()
        self.combo_win_action = QComboBox()
        self.combo_win_action.addItems([t("win_focus"), t("win_close"), t("win_maximize"), t("win_minimize")])
        win_layout.addWidget(QLabel(t("win_name")))
        win_layout.addWidget(self.line_win_name, stretch=1)
        win_layout.addWidget(QLabel(t("win_action")))
        win_layout.addWidget(self.combo_win_action, stretch=1)
        
        self.stacked.addWidget(self.line_cmd)
        self.stacked.addWidget(self.spin_vol)
        self.stacked.addWidget(self.win_widget)
        
        layout.addWidget(QLabel(t("action")))
        layout.addWidget(self.combo, stretch=1)
        layout.addWidget(self.stacked, stretch=2)
        
        self.combo.currentIndexChanged.connect(self.on_combo_change)
        
    def on_combo_change(self):
        text = self.combo.currentText()
        if t("cmd_vol_up") in text or t("cmd_vol_down") in text:
            self.stacked.setCurrentIndex(1)
        elif t("action_window") in text:
            self.stacked.setCurrentIndex(2)
        else:
            self.stacked.setCurrentIndex(0)
            self.line_cmd.setEnabled(t("cmd_custom") in text or t("cmd_sendkey") in text)
            
            if t("cmd_sendkey") in text:
                self.line_cmd.setPlaceholderText(t("ph_sendkey"))
            else:
                self.line_cmd.setPlaceholderText(t("ph_custom"))
                
            if t("cmd_play") in text: self.line_cmd.setText("playerctl play-pause")
            elif t("cmd_next") in text: self.line_cmd.setText("playerctl next")
            elif t("cmd_prev") in text: self.line_cmd.setText("playerctl previous")
            
    def load_data(self, data):
        if not data: 
            self.combo.setCurrentText(t("cmd_custom"))
            self.line_cmd.clear()
            return
            
        cmd = data.get('command', '')
        snd = data.get('sendkey', '')
        
        if snd:
            self.combo.setCurrentText(t("cmd_sendkey"))
            self.line_cmd.setText(snd)
        elif 'wpctl set-volume' in cmd and '%+' in cmd:
            self.combo.setCurrentText(t("cmd_vol_up"))
            match = re.search(r'(\d+)%\+', cmd)
            if match: self.spin_vol.setValue(int(match.group(1)))
        elif 'wpctl set-volume' in cmd and '%-' in cmd:
            self.combo.setCurrentText(t("cmd_vol_down"))
            match = re.search(r'(\d+)%\-', cmd)
            if match: self.spin_vol.setValue(int(match.group(1)))
        elif cmd == "playerctl play-pause": self.combo.setCurrentText(t("cmd_play"))
        elif cmd == "playerctl next": self.combo.setCurrentText(t("cmd_next"))
        elif cmd == "playerctl previous": self.combo.setCurrentText(t("cmd_prev"))
        elif 'window' in data:
            self.combo.setCurrentText(t("action_window"))
            win_data = data['window']
            if isinstance(win_data, dict):
                self.line_win_name.setText(win_data.get('name', ''))
                act = win_data.get('action', '')
                if act == 'focus': self.combo_win_action.setCurrentText(t("win_focus"))
                elif act == 'close': self.combo_win_action.setCurrentText(t("win_close"))
                elif act == 'maximize': self.combo_win_action.setCurrentText(t("win_maximize"))
                elif act == 'minimize': self.combo_win_action.setCurrentText(t("win_minimize"))
        elif cmd:
            self.combo.setCurrentText(t("cmd_custom"))
            self.line_cmd.setText(cmd)
        else:
            self.combo.setCurrentText(t("cmd_custom"))
            self.line_cmd.clear()
            
    def get_data(self):
        text = self.combo.currentText()
        
        if text == t("action_window"):
            name = self.line_win_name.text().strip()
            if not name: return None
            act_txt = self.combo_win_action.currentText()
            act_val = "focus"
            if act_txt == t("win_close"): act_val = "close"
            elif act_txt == t("win_maximize"): act_val = "maximize"
            elif act_txt == t("win_minimize"): act_val = "minimize"
            return {'window': {'name': name, 'action': act_val}}
            
        is_sendkey = False
        
        if text == t("cmd_vol_up"):
            cmd = f"wpctl set-volume @DEFAULT_AUDIO_SINK@ {self.spin_vol.value()}%+"
        elif text == t("cmd_vol_down"):
            cmd = f"wpctl set-volume @DEFAULT_AUDIO_SINK@ {self.spin_vol.value()}%-"
        elif text == t("cmd_sendkey"):
            cmd = self.line_cmd.text()
            is_sendkey = True
        else:
            cmd = self.line_cmd.text()
            
        if not cmd.strip(): return None
        
        if is_sendkey:
            return {'sendkey': cmd}
        else:
            return {'command': cmd}


class ActionWidget(QFrame):
    def __init__(self, name_label):
        super().__init__()
        self.setFrameShape(QFrame.StyledPanel)
        self.setFrameShadow(QFrame.Raised)

        layout = QVBoxLayout(self)
        
        header_layout = QHBoxLayout()
        header_layout.addWidget(QLabel(f"<b>{name_label}</b>"))
        header_layout.addStretch()
        
        header_layout.addWidget(QLabel(t("configure")))
        self.combo_phase = QComboBox()
        self.combo_phase.addItems([t("phase_default"), t("phase_begin"), t("phase_update")])
        header_layout.addWidget(self.combo_phase)
        
        layout.addLayout(header_layout)
        
        self.phase_stack = QStackedWidget()
        self.phase_default = PhaseAction()
        self.phase_begin = PhaseAction()
        self.phase_update = PhaseAction()
        
        self.phase_stack.addWidget(self.phase_default)
        self.phase_stack.addWidget(self.phase_begin)
        self.phase_stack.addWidget(self.phase_update)
        layout.addWidget(self.phase_stack)
        
        self.combo_phase.currentIndexChanged.connect(self.phase_stack.setCurrentIndex)

        param_layout = QHBoxLayout()
        self.spin_interval = QDoubleSpinBox()
        self.spin_interval.setSingleStep(0.01)
        self.spin_interval.setValue(0.02)

        self.spin_thresh = QDoubleSpinBox()
        self.spin_thresh.setSingleStep(0.1)
        self.spin_thresh.setValue(0.3)

        param_layout.addWidget(QLabel(t("interval")))
        param_layout.addWidget(self.spin_interval)
        param_layout.addSpacing(20)
        param_layout.addWidget(QLabel(t("threshold")))
        param_layout.addWidget(self.spin_thresh)
        param_layout.addStretch()
        layout.addLayout(param_layout)

    def load_data(self, data):
        if not data: data = {}
        
        self.spin_interval.setValue(float(data.get('interval', 0.02)))
        self.spin_thresh.setValue(float(data.get('threshold', 0.3)))

        if 'command' in data or 'sendkey' in data:
            self.phase_default.load_data(data)
        elif 'end' in data:
            self.phase_default.load_data(data['end'])
        else:
            self.phase_default.load_data({})
            
        self.phase_begin.load_data(data.get('begin', {}))
        self.phase_update.load_data(data.get('update', {}))

    def get_data(self):
        res = {
            'interval': round(self.spin_interval.value(), 3),
            'threshold': round(self.spin_thresh.value(), 3)
        }
        
        p_def = self.phase_default.get_data()
        p_beg = self.phase_begin.get_data()
        p_upd = self.phase_update.get_data()
        
        if p_beg or p_upd:
            if p_beg: res['begin'] = p_beg
            if p_upd: res['update'] = p_upd
            if p_def: res['end'] = p_def
        else:
            if p_def:
                res.update(p_def)
                
        if not p_def and not p_beg and not p_upd:
            return None
            
        return res

class FusumaEditor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(t("app_title"))
        self.setWindowIcon(QIcon(get_resource_path(os.path.join("assets", "fusuma.png"))))
        self.resize(750, 700)

        self.config_service = FusumaConfigService()
        self.systemd_service = SystemdService()
        self.plugin_service = PluginService()
        self.diagnostic_service = DiagnosticService()
        self.i18n = get_i18n_service()
        
        self.config_list = [{}]
        self.current_idx = 0

        self.ui_map = {
            2: {'swipe': {}, 'pinch': {}, 'rotate': {}, 'hold': None},
            3: {'swipe': {}, 'pinch': {}, 'rotate': {}, 'hold': None},
            4: {'swipe': {}, 'pinch': {}, 'rotate': {}, 'hold': None},
            'tap': {1: None, 2: None, 3: None, 4: None},
            'keypress': {} # managed dynamically
        }

        self.init_ui()
        self.load_config()
        
        self.run_startup_checks()
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_systemd_status)
        self.timer.start(2000)

    def run_startup_checks(self):
        if not self.diagnostic_service.is_fusuma_installed():
            reply = QMessageBox.question(self, t("installer_title"), t("installer_prompt"),
                                         QMessageBox.Yes | QMessageBox.No)
            if reply == QMessageBox.Yes:
                self.run_installer()

        errors = self.diagnostic_service.run_diagnostics()
        if errors:
            msg = "\n".join([f"- {e}" for e in errors])
            QMessageBox.warning(self, t("startup_diag_title"), t("startup_diag_msg", errors=msg))

    def run_installer(self):
        QMessageBox.information(self, t("installer_title"), t("installer_wait"))
        self.statusBar().showMessage(t("installer_running"))
        QApplication.processEvents()
        
        success, output = self.diagnostic_service.install_fusuma_system()
        if success:
            QMessageBox.information(self, t("installer_success_title"), t("installer_success_msg"))
            QApplication.quit()
        else:
            QMessageBox.critical(self, t("installer_error_title"), t("installer_error_msg", err=output))

    def update_systemd_status(self):
        if not hasattr(self, 'lbl_status'): return
        if self.systemd_service.is_active():
            self.lbl_status.setText(t("status_active"))
            self.lbl_status.setStyleSheet("font-weight: bold; color: #27ae60;")
        else:
            self.lbl_status.setText(t("status_inactive"))
            self.lbl_status.setStyleSheet("font-weight: bold; color: #c0392b;")

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        top_layout = QHBoxLayout()
        self.combo_context = QComboBox()
        self.combo_context.currentIndexChanged.connect(self.switch_context)
        
        btn_add_context = QPushButton(t("btn_new_app"))
        btn_add_context.clicked.connect(self.add_context)
        
        btn_del_context = QPushButton(t("btn_del_app"))
        btn_del_context.clicked.connect(self.delete_context)
        
        self.btn_install_plugin = QPushButton(t("btn_install_plugin"))
        self.btn_install_plugin.setStyleSheet("background-color: #f39c12; color: white;")
        self.btn_install_plugin.clicked.connect(self.install_appmatcher_topbar)
        
        if self.plugin_service.is_appmatcher_installed():
            self.btn_install_plugin.setVisible(False)

        top_layout.addWidget(QLabel(t("context")))
        top_layout.addWidget(self.combo_context, stretch=1)
        top_layout.addWidget(btn_add_context)
        top_layout.addWidget(btn_del_context)
        top_layout.addWidget(self.btn_install_plugin)
        
        main_layout.addLayout(top_layout)

        self.tabs = QTabWidget()

        for fingers in [2, 3, 4]:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll_content = QWidget()
            layout = QVBoxLayout(scroll_content)

            if fingers in [3, 4]:
                group_swipe = QGroupBox(t("swipe"))
                swipe_layout = QVBoxLayout(group_swipe)
                directions = {'up': t("swipe_up"), 'down': t("swipe_down"), 'left': t("swipe_left"), 'right': t("swipe_right")}
                for dir_key, dir_name in directions.items():
                    widget = ActionWidget(dir_name)
                    self.ui_map[fingers]['swipe'][dir_key] = widget
                    swipe_layout.addWidget(widget)
                layout.addWidget(group_swipe)

            group_pinch = QGroupBox(t("pinch"))
            pinch_layout = QVBoxLayout(group_pinch)
            for dir_key, dir_name in {'in': t("pinch_in"), 'out': t("pinch_out")}.items():
                widget = ActionWidget(dir_name)
                self.ui_map[fingers]['pinch'][dir_key] = widget
                pinch_layout.addWidget(widget)
            layout.addWidget(group_pinch)

            group_rotate = QGroupBox(t("rotate"))
            rotate_layout = QVBoxLayout(group_rotate)
            for dir_key, dir_name in {'clockwise': t("rotate_cw"), 'counterclockwise': t("rotate_ccw")}.items():
                widget = ActionWidget(dir_name)
                self.ui_map[fingers]['rotate'][dir_key] = widget
                rotate_layout.addWidget(widget)
            layout.addWidget(group_rotate)

            group_hold = QGroupBox(t("hold"))
            hold_layout = QVBoxLayout(group_hold)
            hold_widget = ActionWidget(t("hold_tap"))
            self.ui_map[fingers]['hold'] = hold_widget
            hold_layout.addWidget(hold_widget)
            layout.addWidget(group_hold)

            layout.addStretch()
            scroll.setWidget(scroll_content)
            self.tabs.addTab(scroll, t("tab_gestures", fingers=fingers))

        self.tabs.addTab(self.create_tap_tab(), t("tab_tap"))
        self.tabs.addTab(self.create_keypress_tab(), t("tab_keypress"))
        self.tabs.addTab(self.create_global_settings_tab(), t("tab_global"))
        self.tabs.addTab(self.create_plugins_tab(), t("tab_plugins"))
        self.tabs.addTab(self.create_systemd_tab(), t("tab_systemd"))

        main_layout.addWidget(self.tabs)

        btn_layout = QHBoxLayout()
        btn_reload = QPushButton(t("btn_reload"))
        btn_reload.clicked.connect(self.load_config)
        btn_save = QPushButton(t("btn_save"))
        btn_save.clicked.connect(self.save_config)
        btn_save.setStyleSheet("background-color: #2980b9; color: white; font-weight: bold; padding: 8px;")

        btn_layout.addWidget(btn_reload)
        btn_layout.addWidget(btn_save)
        main_layout.addLayout(btn_layout)

    def create_tap_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        
        for fingers in [1, 2, 3, 4]:
            group = QGroupBox(t("tab_gestures", fingers=fingers))
            group_layout = QVBoxLayout(group)
            widget = ActionWidget(f"Tap")
            self.ui_map['tap'][fingers] = widget
            group_layout.addWidget(widget)
            scroll_layout.addWidget(group)
            
        scroll_layout.addStretch()
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)
        return tab

    def create_keypress_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        btn_add = QPushButton(t("add_keypress"))
        btn_add.setStyleSheet("background-color: #27ae60; color: white; padding: 5px;")
        btn_add.clicked.connect(self.add_keypress_widget)
        layout.addWidget(btn_add)
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.keypress_scroll_content = QWidget()
        self.keypress_layout = QVBoxLayout(self.keypress_scroll_content)
        self.keypress_layout.addStretch()
        
        scroll.setWidget(self.keypress_scroll_content)
        layout.addWidget(scroll)
        return tab

    def add_keypress_widget(self, key_name=None, data=None):
        if not key_name:
            key_name, ok = QInputDialog.getText(self, t("prompt_keypress_title"), t("prompt_keypress_msg"))
            if not ok or not key_name.strip(): return
            key_name = key_name.strip().upper()
            
        group = QGroupBox(key_name)
        group_layout = QHBoxLayout(group)
        
        widget = ActionWidget(key_name)
        if data:
            widget.phase_default.load_data(data)
            widget.phase_begin.load_data(data.get('begin', {}))
            widget.phase_update.load_data(data.get('update', {}))
            
        btn_del = QPushButton(t("del_keypress"))
        btn_del.setStyleSheet("background-color: #c0392b; color: white;")
        btn_del.clicked.connect(group.deleteLater)
        
        group_layout.addWidget(widget, stretch=1)
        group_layout.addWidget(btn_del)
        
        # Insert before the stretch
        self.keypress_layout.insertWidget(self.keypress_layout.count() - 1, group)
        self.ui_map['keypress'][group] = (key_name, widget)

    def create_global_settings_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        info = QLabel(t("global_info"))
        info.setWordWrap(True)
        layout.addWidget(info)
        layout.addSpacing(10)
        
        form = QFormLayout()
        
        self.spin_global_interval = QDoubleSpinBox()
        self.spin_global_interval.setSingleStep(0.01)
        self.spin_global_interval.setValue(0.02)
        
        self.spin_global_threshold = QDoubleSpinBox()
        self.spin_global_threshold.setSingleStep(0.1)
        self.spin_global_threshold.setValue(0.3)
        
        self.line_device = QLineEdit()
        self.line_device.setPlaceholderText(t("ph_device"))
        
        form.addRow(t("global_interval"), self.spin_global_interval)
        form.addRow(t("global_threshold"), self.spin_global_threshold)
        form.addRow(t("global_device"), self.line_device)
        
        btn_desktop = QPushButton(t("btn_desktop"))
        btn_desktop.setStyleSheet("background-color: #8e44ad; color: white; padding: 8px;")
        btn_desktop.clicked.connect(self.create_desktop_shortcut)
        form.addRow("", btn_desktop)
        
        self.combo_lang = QComboBox()
        langs = self.i18n.get_available_languages()
        self.combo_lang.addItems(langs)
        if self.i18n.current_lang in langs:
            self.combo_lang.setCurrentText(self.i18n.current_lang)
        self.combo_lang.currentIndexChanged.connect(self.change_language)
        form.addRow(t("global_lang"), self.combo_lang)
        
        layout.addLayout(form)
        layout.addStretch()
        return tab

    def change_language(self):
        new_lang = self.combo_lang.currentText()
        if new_lang != self.i18n.current_lang:
            self.i18n.save_config(new_lang)
            QMessageBox.information(self, t("msg_lang_title"), t("msg_lang_text", lang=new_lang))
            QApplication.quit()

    def create_plugins_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        info = QLabel(t("plugin_info"))
        info.setWordWrap(True)
        layout.addWidget(info)
        layout.addSpacing(10)
        
        plugins = [
            ("fusuma-plugin-appmatcher", "Permite gestos diferentes dependiendo de la aplicación que tengas en pantalla."),
            ("fusuma-plugin-sendkey", "Mejor rendimiento y menor latencia para enviar atajos de teclado (especialmente útil en Wayland)."),
            ("fusuma-plugin-wmctrl", "Integración con gestores de ventanas X11 para enfocar o mover ventanas."),
            ("fusuma-plugin-keypress", "Lanza comandos al presionar una tecla física específica."),
            ("fusuma-plugin-tap", "Habilita gestos avanzados para toques de pantalla (taps) en lugar de deslizamientos.")
        ]
        
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        
        for name, desc in plugins:
            group = QGroupBox(name)
            h_layout = QHBoxLayout(group)
            
            lbl_desc = QLabel(desc)
            lbl_desc.setWordWrap(True)
            
            btn_install = QPushButton()
            
            if self.plugin_service.is_plugin_installed(name):
                btn_install.setText(t("plugin_uninstall"))
                btn_install.setStyleSheet("background-color: #c0392b; color: white; padding: 5px 15px;")
            else:
                btn_install.setText(t("plugin_install"))
                btn_install.setStyleSheet("background-color: #2980b9; color: white; padding: 5px 15px;")
                
            btn_install.clicked.connect(lambda checked, n=name, b=btn_install: self.toggle_generic_plugin(n, b))
                
            h_layout.addWidget(lbl_desc, stretch=1)
            h_layout.addWidget(btn_install)
            scroll_layout.addWidget(group)
            
        scroll_layout.addStretch()
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll)
        return tab

    def create_systemd_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)

        info = QLabel(t("sys_info"))
        layout.addWidget(info)

        group_create = QGroupBox(t("sys_step1"))
        form_create = QFormLayout()

        detected_path = self.systemd_service.get_detected_path()
        self.line_exec_path = QLineEdit(detected_path)
        form_create.addRow(t("sys_exec_path"), self.line_exec_path)

        btn_create_srv = QPushButton(t("sys_btn_generate"))
        btn_create_srv.clicked.connect(self.generate_systemd_service)
        form_create.addRow("", btn_create_srv)

        group_create.setLayout(form_create)
        layout.addWidget(group_create)

        group_control = QGroupBox(t("sys_step2"))
        control_layout = QHBoxLayout()

        self.lbl_status = QLabel(t("status_searching"))
        self.lbl_status.setStyleSheet("font-weight: bold; color: gray;")

        btn_enable = QPushButton(t("sys_btn_enable"))
        btn_enable.setStyleSheet("background-color: #27ae60; color: white;")
        btn_enable.clicked.connect(self.enable_systemd_service)
        
        btn_restart = QPushButton(t("sys_btn_restart"))
        btn_restart.setStyleSheet("background-color: #f39c12; color: white;")
        btn_restart.clicked.connect(self.restart_systemd_service)

        btn_stop = QPushButton(t("sys_btn_stop"))
        btn_stop.setStyleSheet("background-color: #c0392b; color: white;")
        btn_stop.clicked.connect(self.stop_systemd_service)

        control_layout.addWidget(self.lbl_status)
        control_layout.addStretch()
        control_layout.addWidget(btn_enable)
        control_layout.addWidget(btn_restart)
        control_layout.addWidget(btn_stop)
        group_control.setLayout(control_layout)
        layout.addWidget(group_control)

        layout.addStretch()
        return tab

    def create_desktop_shortcut(self):
        desktop_dir = Path.home() / ".local" / "share" / "applications"
        desktop_dir.mkdir(parents=True, exist_ok=True)
        
        shortcut_path = desktop_dir / "fusuma-gui.desktop"
        
        icon_dir = Path.home() / ".local" / "share" / "icons" / "hicolor" / "256x256" / "apps"
        icon_dir.mkdir(parents=True, exist_ok=True)
        icon_dest = icon_dir / "fusuma.png"
        
        try:
            import shutil
            shutil.copyfile(get_resource_path(os.path.join("assets", "fusuma.png")), icon_dest)
        except Exception:
            pass
            
        if getattr(sys, 'frozen', False):
            exec_cmd = sys.executable
        else:
            exec_cmd = f"python3 {Path(__file__).resolve()}"
            
        content = f"""[Desktop Entry]
Name=Fusuma Config
Comment=Configurador visual para gestos de Fusuma
Exec={exec_cmd}
Icon={icon_dest}
Terminal=false
Type=Application
Categories=Settings;HardwareSettings;
"""
        with open(shortcut_path, 'w') as f:
            f.write(content)
            
        import stat
        os.chmod(shortcut_path, shortcut_path.stat().st_mode | stat.S_IEXEC)
        QMessageBox.information(self, t("shortcut_title"), t("shortcut_msg"))

    def install_appmatcher_topbar(self):
        self.btn_install_plugin.setText(t("plugin_installing"))
        self.btn_install_plugin.setEnabled(False)
        QApplication.processEvents()
        
        success = self.plugin_service.install_appmatcher()
        if success:
            QMessageBox.information(self, t("msg_success"), t("msg_appmatcher_ok"))
            self.btn_install_plugin.setVisible(False)
            self.init_ui() 
        else:
            self.btn_install_plugin.setText(t("btn_install_plugin"))
            self.btn_install_plugin.setEnabled(True)
            QMessageBox.critical(self, t("msg_error"), t("msg_appmatcher_err"))

    def toggle_generic_plugin(self, plugin_name, btn):
        is_installed = self.plugin_service.is_plugin_installed(plugin_name)
        
        if is_installed:
            btn.setText(t("plugin_uninstalling"))
            btn.setEnabled(False)
            QApplication.processEvents()
            
            success = self.plugin_service.uninstall_plugin(plugin_name)
            if success:
                btn.setText(t("plugin_install"))
                btn.setStyleSheet("background-color: #2980b9; color: white; padding: 5px 15px;")
                btn.setEnabled(True)
                QMessageBox.information(self, t("msg_success"), t("msg_plugin_uninstalled", plugin=plugin_name))
                if plugin_name == "fusuma-plugin-appmatcher":
                    self.btn_install_plugin.setVisible(True)
            else:
                btn.setText(t("plugin_uninstall"))
                btn.setEnabled(True)
                QMessageBox.critical(self, t("msg_error"), t("msg_plugin_uninstall_err", plugin=plugin_name))
        else:
            btn.setText(t("plugin_installing"))
            btn.setEnabled(False)
            QApplication.processEvents()
            
            success = self.plugin_service.install_plugin(plugin_name)
            if success:
                btn.setText(t("plugin_uninstall"))
                btn.setStyleSheet("background-color: #c0392b; color: white; padding: 5px 15px;")
                btn.setEnabled(True)
                QMessageBox.information(self, t("msg_success"), t("msg_plugin_ok", plugin=plugin_name))
                if plugin_name == "fusuma-plugin-appmatcher":
                    self.btn_install_plugin.setVisible(False)
            else:
                btn.setText(t("plugin_install"))
                btn.setEnabled(True)
                QMessageBox.critical(self, t("msg_error"), t("msg_plugin_err", plugin=plugin_name))

    def update_combo(self):
        self.combo_context.blockSignals(True)
        self.combo_context.clear()
        for i, doc in enumerate(self.config_list):
            if i == 0 or 'context' not in doc:
                self.combo_context.addItem(t("context_global"))
            else:
                app = doc['context'].get('application', f'App {i}')
                self.combo_context.addItem(f"App: {app}")
        self.combo_context.setCurrentIndex(self.current_idx)
        self.combo_context.blockSignals(False)

    def switch_context(self, index):
        if index < 0 or index >= len(self.config_list): return
        self.save_ui_to_memory()
        self.current_idx = index
        self.load_memory_to_ui()

    def add_context(self):
        text, ok = QInputDialog.getText(self, t("prompt_new_app_title"), t("prompt_new_app_msg"))
        if ok and text.strip():
            self.save_ui_to_memory()
            new_doc = {'context': {'application': text.strip()}}
            self.config_list.append(new_doc)
            self.current_idx = len(self.config_list) - 1
            self.update_combo()
            self.load_memory_to_ui()

    def delete_context(self):
        if self.current_idx == 0:
            QMessageBox.warning(self, t("msg_warning"), t("msg_del_app_err"))
            return
        
        reply = QMessageBox.question(self, t("prompt_del_app_title"), t("prompt_del_app_msg"), 
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.config_list.pop(self.current_idx)
            self.current_idx = 0
            self.update_combo()
            self.load_memory_to_ui()

    def save_ui_to_memory(self):
        if not self.config_list: return
        doc = self.config_list[self.current_idx]

        if self.current_idx == 0:
            doc['interval'] = round(self.spin_global_interval.value(), 3)
            doc['threshold'] = round(self.spin_global_threshold.value(), 3)
            
            dev_str = self.line_device.text().strip()
            if dev_str:
                if 'plugin' not in doc: doc['plugin'] = {}
                if 'inputs' not in doc['plugin']: doc['plugin']['inputs'] = {}
                if 'libinput_command_input' not in doc['plugin']['inputs']: doc['plugin']['inputs']['libinput_command_input'] = {}
                doc['plugin']['inputs']['libinput_command_input']['device'] = dev_str
            else:
                if 'plugin' in doc and 'inputs' in doc['plugin'] and 'libinput_command_input' in doc['plugin']['inputs']:
                    doc['plugin']['inputs']['libinput_command_input'].pop('device', None)

        for key in ['swipe', 'pinch', 'rotate', 'hold', 'tap', 'keypress']:
            if key not in doc: doc[key] = {}

        for fingers in [2, 3, 4]:
            if fingers in [3, 4]:
                if fingers not in doc['swipe']: doc['swipe'][fingers] = {}
                for dir_key, widget in self.ui_map[fingers]['swipe'].items():
                    data = widget.get_data()
                    if data:
                        doc['swipe'][fingers][dir_key] = data
                    elif dir_key in doc['swipe'][fingers]:
                        del doc['swipe'][fingers][dir_key]
                if not doc['swipe'][fingers]: del doc['swipe'][fingers]

            if fingers not in doc['pinch']: doc['pinch'][fingers] = {}
            for dir_key, widget in self.ui_map[fingers]['pinch'].items():
                data = widget.get_data()
                if data:
                    doc['pinch'][fingers][dir_key] = data
                elif dir_key in doc['pinch'][fingers]:
                    del doc['pinch'][fingers][dir_key]
            if not doc['pinch'][fingers]: del doc['pinch'][fingers]

            if fingers not in doc['rotate']: doc['rotate'][fingers] = {}
            for dir_key, widget in self.ui_map[fingers]['rotate'].items():
                data = widget.get_data()
                if data:
                    doc['rotate'][fingers][dir_key] = data
                elif dir_key in doc['rotate'][fingers]:
                    del doc['rotate'][fingers][dir_key]
            if not doc['rotate'][fingers]: del doc['rotate'][fingers]

            hold_data = self.ui_map[fingers]['hold'].get_data()
            if hold_data:
                doc['hold'][fingers] = hold_data
            elif fingers in doc['hold']:
                del doc['hold'][fingers]

        for fingers in [1, 2, 3, 4]:
            tap_data = self.ui_map['tap'][fingers].get_data()
            if tap_data: doc['tap'][fingers] = tap_data
            elif fingers in doc['tap']: del doc['tap'][fingers]

        doc['keypress'] = {}
        for i in range(self.keypress_layout.count() - 1):
            item = self.keypress_layout.itemAt(i)
            if item and item.widget():
                group = item.widget()
                if group in self.ui_map['keypress']:
                    key_name, widget = self.ui_map['keypress'][group]
                    data = widget.get_data()
                    if data: doc['keypress'][key_name] = data

        for key in ['swipe', 'pinch', 'rotate', 'hold', 'tap', 'keypress']:
            if not doc.get(key): doc.pop(key, None)

    def load_memory_to_ui(self):
        if not self.config_list: return
        doc = self.config_list[self.current_idx]

        if self.current_idx == 0:
            if 'interval' in doc: self.spin_global_interval.setValue(float(doc['interval']))
            if 'threshold' in doc: self.spin_global_threshold.setValue(float(doc['threshold']))
            
            try:
                dev = doc.get('plugin', {}).get('inputs', {}).get('libinput_command_input', {}).get('device', '')
                self.line_device.setText(str(dev))
            except Exception:
                self.line_device.clear()

        swipes = doc.get('swipe', {})
        pinches = doc.get('pinch', {})
        rotates = doc.get('rotate', {})
        holds = doc.get('hold', {})
        taps = doc.get('tap', {})
        keypresses = doc.get('keypress', {})

        for fingers in [2, 3, 4]:
            if fingers in [3, 4]:
                f_swipes = swipes.get(fingers, {})
                for dir_key, widget in self.ui_map[fingers]['swipe'].items():
                    widget.load_data(f_swipes.get(dir_key, {}))

            f_pinches = pinches.get(fingers, {})
            for dir_key, widget in self.ui_map[fingers]['pinch'].items():
                widget.load_data(f_pinches.get(dir_key, {}))

            f_rotates = rotates.get(fingers, {})
            for dir_key, widget in self.ui_map[fingers]['rotate'].items():
                widget.load_data(f_rotates.get(dir_key, {}))

            widget_hold = self.ui_map[fingers]['hold']
            widget_hold.load_data(holds.get(fingers, {}))

        for fingers in [1, 2, 3, 4]:
            self.ui_map['tap'][fingers].load_data(taps.get(fingers, {}))

        for i in reversed(range(self.keypress_layout.count() - 1)):
            item = self.keypress_layout.itemAt(i)
            if item and item.widget():
                w = item.widget()
                self.keypress_layout.removeWidget(w)
                w.deleteLater()
        self.ui_map['keypress'].clear()

        for key_name, data in keypresses.items():
            self.add_keypress_widget(key_name, data)

    def generate_systemd_service(self):
        exec_path = self.line_exec_path.text().strip()
        try:
            service_file = self.systemd_service.create_service(exec_path)
            QMessageBox.information(self, t("msg_success"), t("msg_sys_gen_ok", path=service_file))
        except Exception as e:
            QMessageBox.critical(self, t("msg_error"), t("msg_sys_gen_err", err=str(e)))

    def enable_systemd_service(self):
        try:
            self.systemd_service.enable_and_start()
            QMessageBox.information(self, t("status_active"), t("msg_sys_en_ok"))
            self.update_systemd_status()
        except Exception as e:
            QMessageBox.critical(self, t("msg_error"), t("msg_sys_en_err", err=str(e)))

    def restart_systemd_service(self):
        try:
            self.systemd_service.restart()
            self.statusBar().showMessage(t("msg_sys_res_ok"), 3000)
            self.update_systemd_status()
        except Exception as e:
            QMessageBox.warning(self, t("msg_warning"), t("msg_sys_res_err", err=str(e)))

    def stop_systemd_service(self):
        try:
            self.systemd_service.stop_and_disable()
            QMessageBox.information(self, t("status_inactive"), t("msg_sys_stop_ok"))
            self.update_systemd_status()
        except Exception as e:
            QMessageBox.warning(self, t("msg_warning"), t("msg_sys_stop_err", err=str(e)))

    def load_config(self):
        if not self.config_service.exists(): return
        try:
            self.config_list = self.config_service.load()
            if not self.config_list: self.config_list = [{}]
            self.current_idx = 0
            self.update_combo()
            self.load_memory_to_ui()
            self.statusBar().showMessage(t("msg_save_sync"), 3000)
        except Exception as e:
            QMessageBox.critical(self, t("msg_error"), str(e))

    def save_config(self):
        try:
            self.save_ui_to_memory()
            self.config_service.save(self.config_list)
            self.statusBar().showMessage(t("msg_save_ok"), 3000)
            QMessageBox.information(self, t("msg_save_info_title"), t("msg_save_info"))
        except Exception as e:
            QMessageBox.critical(self, t("msg_save_err"), str(e))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    
    icon_path = get_resource_path(os.path.join("assets", "fusuma.png"))
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
        
    window = FusumaEditor()
    window.show()
    sys.exit(app.exec())
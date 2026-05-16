import sys
import re
import os
from pathlib import Path
from services.config_service import FusumaConfigService
from services.systemd_service import SystemdService
from services.plugin_service import PluginService
from PySide6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                               QHBoxLayout, QLabel, QLineEdit, QSpinBox, QDoubleSpinBox,
                               QPushButton, QComboBox, QTabWidget, QScrollArea,
                               QMessageBox, QStackedWidget, QFrame, QFormLayout, QGroupBox, QInputDialog)
from PySide6.QtCore import Qt, QTimer

from services.diagnostic_service import DiagnosticService

class PhaseAction(QWidget):
    def __init__(self):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.combo = QComboBox()
        self.combo.addItems([
            "Comando Personalizado (xdotool)",
            "Atajo Teclado (Sendkey/Wayland)",
            "Subir Volumen",
            "Bajar Volumen",
            "Play / Pause",
            "Canción Siguiente",
            "Canción Anterior"
        ])
        
        self.stacked = QStackedWidget()
        self.line_cmd = QLineEdit()
        self.line_cmd.setPlaceholderText("Ej: xdotool key super")
        
        self.spin_vol = QSpinBox()
        self.spin_vol.setRange(1, 100)
        self.spin_vol.setSuffix(" %")
        
        self.stacked.addWidget(self.line_cmd)
        self.stacked.addWidget(self.spin_vol)
        
        layout.addWidget(QLabel("Acción:"))
        layout.addWidget(self.combo, stretch=1)
        layout.addWidget(self.stacked, stretch=2)
        
        self.combo.currentIndexChanged.connect(self.on_combo_change)
        
    def on_combo_change(self):
        text = self.combo.currentText()
        if "Volumen" in text:
            self.stacked.setCurrentIndex(1)
        else:
            self.stacked.setCurrentIndex(0)
            self.line_cmd.setEnabled("Comando Personalizado" in text or "Sendkey" in text)
            
            if "Sendkey" in text:
                self.line_cmd.setPlaceholderText("Ej: LEFTSHIFT+LEFTCTRL+T")
            else:
                self.line_cmd.setPlaceholderText("Ej: xdotool key super")
                
            if text == "Play / Pause": self.line_cmd.setText("playerctl play-pause")
            elif text == "Canción Siguiente": self.line_cmd.setText("playerctl next")
            elif text == "Canción Anterior": self.line_cmd.setText("playerctl previous")
            
    def load_data(self, data):
        if not data: 
            self.combo.setCurrentText("Comando Personalizado (xdotool)")
            self.line_cmd.clear()
            return
            
        cmd = data.get('command', '')
        snd = data.get('sendkey', '')
        
        if snd:
            self.combo.setCurrentText("Atajo Teclado (Sendkey/Wayland)")
            self.line_cmd.setText(snd)
        elif 'wpctl set-volume' in cmd and '%+' in cmd:
            self.combo.setCurrentText("Subir Volumen")
            match = re.search(r'(\d+)%\+', cmd)
            if match: self.spin_vol.setValue(int(match.group(1)))
        elif 'wpctl set-volume' in cmd and '%-' in cmd:
            self.combo.setCurrentText("Bajar Volumen")
            match = re.search(r'(\d+)%\-', cmd)
            if match: self.spin_vol.setValue(int(match.group(1)))
        elif cmd == "playerctl play-pause": self.combo.setCurrentText("Play / Pause")
        elif cmd == "playerctl next": self.combo.setCurrentText("Canción Siguiente")
        elif cmd == "playerctl previous": self.combo.setCurrentText("Canción Anterior")
        elif cmd:
            self.combo.setCurrentText("Comando Personalizado (xdotool)")
            self.line_cmd.setText(cmd)
        else:
            self.combo.setCurrentText("Comando Personalizado (xdotool)")
            self.line_cmd.clear()
            
    def get_data(self):
        text = self.combo.currentText()
        is_sendkey = False
        
        if text == "Subir Volumen":
            cmd = f"wpctl set-volume @DEFAULT_AUDIO_SINK@ {self.spin_vol.value()}%+"
        elif text == "Bajar Volumen":
            cmd = f"wpctl set-volume @DEFAULT_AUDIO_SINK@ {self.spin_vol.value()}%-"
        elif "Sendkey" in text:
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
        
        header_layout.addWidget(QLabel("Configurar:"))
        self.combo_phase = QComboBox()
        self.combo_phase.addItems(["Al Finalizar (Por defecto)", "Al Iniciar (begin)", "Durante (update)"])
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

        param_layout.addWidget(QLabel("Intervalo:"))
        param_layout.addWidget(self.spin_interval)
        param_layout.addSpacing(20)
        param_layout.addWidget(QLabel("Sensibilidad:"))
        param_layout.addWidget(self.spin_thresh)
        param_layout.addStretch()
        layout.addLayout(param_layout)

    def load_data(self, data):
        if not data: data = {}
        
        self.spin_interval.setValue(float(data.get('interval', 0.02)))
        self.spin_thresh.setValue(float(data.get('threshold', 0.3)))

        # Load simple mode or 'end' phase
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
        self.setWindowTitle("Fusuma UI - Editor Avanzado")
        self.resize(750, 700)

        self.config_service = FusumaConfigService()
        self.systemd_service = SystemdService()
        self.plugin_service = PluginService()
        self.diagnostic_service = DiagnosticService()
        
        self.config_list = [{}]
        self.current_idx = 0

        self.ui_map = {
            2: {'swipe': {}, 'pinch': {}, 'rotate': {}, 'hold': None},
            3: {'swipe': {}, 'pinch': {}, 'rotate': {}, 'hold': None},
            4: {'swipe': {}, 'pinch': {}, 'rotate': {}, 'hold': None}
        }

        self.init_ui()
        self.load_config()
        
        # UI Startup logic
        self.run_startup_checks()
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.update_systemd_status)
        self.timer.start(2000)

    def run_startup_checks(self):
        errors = self.diagnostic_service.run_diagnostics()
        if errors:
            msg = "\n".join([f"- {e}" for e in errors])
            QMessageBox.warning(self, "Diagnóstico Inicial", f"Se detectaron problemas:\n\n{msg}")

    def update_systemd_status(self):
        if not hasattr(self, 'lbl_status'): return
        if self.systemd_service.is_active():
            self.lbl_status.setText("Estado: ACTIVO")
            self.lbl_status.setStyleSheet("font-weight: bold; color: #27ae60;")
        else:
            self.lbl_status.setText("Estado: INACTIVO")
            self.lbl_status.setStyleSheet("font-weight: bold; color: #c0392b;")

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)

        # --- Top Bar (Appmatcher Context) ---
        top_layout = QHBoxLayout()
        self.combo_context = QComboBox()
        self.combo_context.currentIndexChanged.connect(self.switch_context)
        
        btn_add_context = QPushButton("Nueva App")
        btn_add_context.clicked.connect(self.add_context)
        
        btn_del_context = QPushButton("Eliminar App")
        btn_del_context.clicked.connect(self.delete_context)
        
        self.btn_install_plugin = QPushButton("Instalar Plugin Appmatcher")
        self.btn_install_plugin.setStyleSheet("background-color: #f39c12; color: white;")
        self.btn_install_plugin.clicked.connect(self.install_appmatcher_topbar)
        
        if self.plugin_service.is_appmatcher_installed():
            self.btn_install_plugin.setVisible(False)

        top_layout.addWidget(QLabel("Contexto:"))
        top_layout.addWidget(self.combo_context, stretch=1)
        top_layout.addWidget(btn_add_context)
        top_layout.addWidget(btn_del_context)
        top_layout.addWidget(self.btn_install_plugin)
        
        main_layout.addLayout(top_layout)

        self.tabs = QTabWidget()

        # --- Pestañas de Gestos ---
        for fingers in [2, 3, 4]:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll_content = QWidget()
            layout = QVBoxLayout(scroll_content)

            # --- Swipe ---
            if fingers in [3, 4]:
                group_swipe = QGroupBox("Deslizamiento (Swipe)")
                swipe_layout = QVBoxLayout(group_swipe)
                directions = {'up': 'Arriba', 'down': 'Abajo', 'left': 'Izquierda', 'right': 'Derecha'}
                for dir_key, dir_name in directions.items():
                    widget = ActionWidget(f"Deslizar {dir_name} ({dir_key})")
                    self.ui_map[fingers]['swipe'][dir_key] = widget
                    swipe_layout.addWidget(widget)
                layout.addWidget(group_swipe)

            # --- Pinch ---
            group_pinch = QGroupBox("Pellizco (Pinch)")
            pinch_layout = QVBoxLayout(group_pinch)
            for dir_key, dir_name in {'in': 'Adentro (In)', 'out': 'Afuera (Out)'}.items():
                widget = ActionWidget(f"Pellizco {dir_name}")
                self.ui_map[fingers]['pinch'][dir_key] = widget
                pinch_layout.addWidget(widget)
            layout.addWidget(group_pinch)

            # --- Rotate ---
            group_rotate = QGroupBox("Rotación (Rotate)")
            rotate_layout = QVBoxLayout(group_rotate)
            for dir_key, dir_name in {'clockwise': 'Horario', 'counterclockwise': 'Antihorario'}.items():
                widget = ActionWidget(f"Rotación {dir_name}")
                self.ui_map[fingers]['rotate'][dir_key] = widget
                rotate_layout.addWidget(widget)
            layout.addWidget(group_rotate)

            # --- Hold ---
            group_hold = QGroupBox("Tap / Mantener (Hold)")
            hold_layout = QVBoxLayout(group_hold)
            hold_widget = ActionWidget("Tap Largo / Mantener")
            self.ui_map[fingers]['hold'] = hold_widget
            hold_layout.addWidget(hold_widget)
            layout.addWidget(group_hold)

            layout.addStretch()
            scroll.setWidget(scroll_content)
            self.tabs.addTab(scroll, f"Gestos {fingers} Dedos")

        # --- Pestaña Ajustes Globales ---
        self.tabs.addTab(self.create_global_settings_tab(), "Ajustes Globales")

        # --- Pestaña Gestor de Plugins ---
        self.tabs.addTab(self.create_plugins_tab(), "Plugins")

        # --- Pestaña de Systemd ---
        self.tabs.addTab(self.create_systemd_tab(), "Autostart (Systemd)")

        main_layout.addWidget(self.tabs)

        # Botones Inferiores Globales
        btn_layout = QHBoxLayout()
        btn_reload = QPushButton("Recargar YAML")
        btn_reload.clicked.connect(self.load_config)
        btn_save = QPushButton("Guardar Configuración")
        btn_save.clicked.connect(self.save_config)
        btn_save.setStyleSheet("background-color: #2980b9; color: white; font-weight: bold; padding: 8px;")

        btn_layout.addWidget(btn_reload)
        btn_layout.addWidget(btn_save)
        main_layout.addLayout(btn_layout)

    def create_global_settings_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        info = QLabel("Configuraciones que aplican a todos los gestos por defecto (si no son sobreescritas a nivel de gesto o aplicación).")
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
        self.line_device.setPlaceholderText("Ej: /dev/input/eventX o dejar vacío")
        
        form.addRow("Intervalo Global (interval):", self.spin_global_interval)
        form.addRow("Sensibilidad Global (threshold):", self.spin_global_threshold)
        form.addRow("Filtrar por Dispositivo (opcional):", self.line_device)
        
        btn_desktop = QPushButton("Crear acceso directo (.desktop) en el sistema")
        btn_desktop.setStyleSheet("background-color: #8e44ad; color: white; padding: 8px;")
        btn_desktop.clicked.connect(self.create_desktop_shortcut)
        form.addRow("", btn_desktop)
        
        layout.addLayout(form)
        layout.addStretch()
        return tab

    def create_plugins_tab(self):
        tab = QWidget()
        layout = QVBoxLayout(tab)
        
        info = QLabel("Fusuma soporta extensiones mediante plugins. Instalar estos componentes habilita funcionalidades avanzadas.")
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
                btn_install.setText("Instalado")
                btn_install.setEnabled(False)
            else:
                btn_install.setText("Instalar")
                btn_install.setStyleSheet("background-color: #2980b9; color: white; padding: 5px 15px;")
                btn_install.clicked.connect(lambda checked, n=name, b=btn_install: self.install_generic_plugin(n, b))
                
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

        info = QLabel(
            "Fusuma debe ejecutarse en segundo plano para que los gestos funcionen siempre.\n"
            "Aquí podés crear un servicio de usuario en Systemd para que arranque con tu sesión."
        )
        layout.addWidget(info)

        group_create = QGroupBox("1. Archivo de Servicio")
        form_create = QFormLayout()

        detected_path = self.systemd_service.get_detected_path()
        self.line_exec_path = QLineEdit(detected_path)
        form_create.addRow("Ruta del ejecutable:", self.line_exec_path)

        btn_create_srv = QPushButton("Generar fusuma.service")
        btn_create_srv.clicked.connect(self.generate_systemd_service)
        form_create.addRow("", btn_create_srv)

        group_create.setLayout(form_create)
        layout.addWidget(group_create)

        group_control = QGroupBox("2. Control de Systemd")
        control_layout = QHBoxLayout()

        self.lbl_status = QLabel("Estado: Buscando...")
        self.lbl_status.setStyleSheet("font-weight: bold; color: gray;")

        btn_enable = QPushButton("Habilitar/Arrancar")
        btn_enable.setStyleSheet("background-color: #27ae60; color: white;")
        btn_enable.clicked.connect(self.enable_systemd_service)
        
        btn_restart = QPushButton("Reiniciar")
        btn_restart.setStyleSheet("background-color: #f39c12; color: white;")
        btn_restart.clicked.connect(self.restart_systemd_service)

        btn_stop = QPushButton("Detener")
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

    # === Lógica Desktop ===
    def create_desktop_shortcut(self):
        desktop_dir = Path.home() / ".local" / "share" / "applications"
        desktop_dir.mkdir(parents=True, exist_ok=True)
        
        shortcut_path = desktop_dir / "fusuma-gui.desktop"
        script_path = Path(__file__).resolve()
        
        content = f"""[Desktop Entry]
Name=Fusuma Config
Comment=Configurador visual para gestos de Fusuma
Exec=python3 {script_path}
Icon=preferences-desktop-touchpad
Terminal=false
Type=Application
Categories=Settings;HardwareSettings;
"""
        try:
            with open(shortcut_path, 'w') as f:
                f.write(content)
            os.chmod(shortcut_path, 0o755)
            QMessageBox.information(self, "Acceso Directo Creado", f"Se creó el lanzador correctamente en:\n{shortcut_path}\n\nDeberías poder encontrar 'Fusuma Config' en el menú de aplicaciones de tu sistema.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo crear el acceso directo:\n{str(e)}")

    # === Lógica de Plugins y Contextos ===
    def install_appmatcher_topbar(self):
        self.btn_install_plugin.setText("Instalando...")
        self.btn_install_plugin.setEnabled(False)
        QApplication.processEvents()
        
        success = self.plugin_service.install_appmatcher()
        if success:
            QMessageBox.information(self, "Éxito", "¡Plugin Appmatcher instalado correctamente!")
            self.btn_install_plugin.setVisible(False)
            self.init_ui() 
        else:
            self.btn_install_plugin.setText("Instalar Plugin Appmatcher")
            self.btn_install_plugin.setEnabled(True)
            QMessageBox.critical(self, "Error", "No se pudo instalar el plugin. Verificá que Ruby y gem estén instalados.")

    def install_generic_plugin(self, plugin_name, btn):
        btn.setText("Instalando...")
        btn.setEnabled(False)
        QApplication.processEvents()
        
        success = self.plugin_service.install_plugin(plugin_name)
        if success:
            btn.setText("Instalado")
            btn.setStyleSheet("")
            QMessageBox.information(self, "Éxito", f"¡{plugin_name} instalado correctamente!")
            if plugin_name == "fusuma-plugin-appmatcher":
                self.btn_install_plugin.setVisible(False)
        else:
            btn.setText("Instalar")
            btn.setEnabled(True)
            QMessageBox.critical(self, "Error", f"Fallo al instalar {plugin_name}.")

    def update_combo(self):
        self.combo_context.blockSignals(True)
        self.combo_context.clear()
        for i, doc in enumerate(self.config_list):
            if i == 0 or 'context' not in doc:
                self.combo_context.addItem("Contexto Global (Por Defecto)")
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
        text, ok = QInputDialog.getText(self, "Agregar Contexto", "Nombre de la aplicación (ej: Google-chrome):")
        if ok and text.strip():
            self.save_ui_to_memory()
            new_doc = {'context': {'application': text.strip()}}
            self.config_list.append(new_doc)
            self.current_idx = len(self.config_list) - 1
            self.update_combo()
            self.load_memory_to_ui()

    def delete_context(self):
        if self.current_idx == 0:
            QMessageBox.warning(self, "No permitido", "No podés eliminar el contexto global.")
            return
        
        reply = QMessageBox.question(self, "Confirmar Eliminación", 
                                     "¿Seguro que querés eliminar esta configuración de aplicación?", 
                                     QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            self.config_list.pop(self.current_idx)
            self.current_idx = 0
            self.update_combo()
            self.load_memory_to_ui()

    # === Lógica de UI -> Memoria ===
    def save_ui_to_memory(self):
        if not self.config_list: return
        doc = self.config_list[self.current_idx]

        # Ajustes Globales solo en la raíz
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

        for key in ['swipe', 'pinch', 'rotate', 'hold']:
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

        for key in ['swipe', 'pinch', 'rotate', 'hold']:
            if not doc.get(key): doc.pop(key, None)

    def load_memory_to_ui(self):
        if not self.config_list: return
        doc = self.config_list[self.current_idx]

        # Cargar Ajustes Globales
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

    # === Systemd ===
    def generate_systemd_service(self):
        exec_path = self.line_exec_path.text().strip()
        try:
            service_file = self.systemd_service.create_service(exec_path)
            QMessageBox.information(self, "Éxito", f"Archivo generado correctamente en:\n{service_file}\n\nAhora podés habilitar el servicio.")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"No se pudo crear el archivo:\n{str(e)}")

    def enable_systemd_service(self):
        try:
            self.systemd_service.enable_and_start()
            QMessageBox.information(self, "Activo", "¡Servicio habilitado y ejecutándose!\nFusuma ahora arrancará con el sistema.")
            self.update_systemd_status()
        except Exception as e:
            QMessageBox.critical(self, "Error de Systemd", f"No se pudo arrancar el servicio. ¿Ya creaste el archivo?\n\nDetalles: {e}")

    def restart_systemd_service(self):
        try:
            self.systemd_service.restart()
            self.statusBar().showMessage("Servicio reiniciado exitosamente", 3000)
            self.update_systemd_status()
        except Exception as e:
            QMessageBox.warning(self, "Atención", f"Hubo un problema al reiniciar el servicio.\n\nDetalles: {e}")

    def stop_systemd_service(self):
        try:
            self.systemd_service.stop_and_disable()
            QMessageBox.information(self, "Detenido", "El servicio ha sido detenido y deshabilitado.")
            self.update_systemd_status()
        except Exception as e:
            QMessageBox.warning(self, "Atención", f"Hubo un problema al detener el servicio (capaz no estaba corriendo).\n\nDetalles: {e}")

    # === File I/O ===
    def load_config(self):
        if not self.config_service.exists(): return
        try:
            self.config_list = self.config_service.load()
            if not self.config_list: self.config_list = [{}]
            self.current_idx = 0
            self.update_combo()
            self.load_memory_to_ui()
            self.statusBar().showMessage("Sincronizado con config.yml", 3000)
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def save_config(self):
        try:
            self.save_ui_to_memory()
            self.config_service.save(self.config_list)
            self.statusBar().showMessage("Guardado exitoso.", 3000)
            QMessageBox.information(self, "Configuración Guardada", "Los cambios se guardaron en el archivo YAML.\n\nSi el servicio Systemd está corriendo, reinicialo desde la pestaña 'Autostart' para aplicar los nuevos gestos.")
        except Exception as e:
            QMessageBox.critical(self, "Error al guardar", str(e))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = FusumaEditor()
    window.show()
    sys.exit(app.exec())
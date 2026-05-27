import sys
import os
import subprocess
import time
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QPushButton, QFrame, QMessageBox,
                             QComboBox, QTextEdit, QGroupBox, QStackedWidget, QScrollArea,
                             QCheckBox, QSystemTrayIcon, QMenu)
from PyQt5.QtCore import Qt, QTimer, QSize, QSettings
from PyQt5.QtGui import QPainter, QColor, QBrush, QFont, QPen, QPainterPath, QIcon, QPixmap

class ShieldConnectButton(QPushButton):
    """Кастомная кнопка-щит с неоновым свечением в стиле INCY"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(160, 160)
        self.setCursor(Qt.PointingHandCursor)
        
        self.status = "disconnected" # disconnected, connecting, connected
        self.angle = 0
        
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.rotate_ring)
        
    def rotate_ring(self):
        if self.status == "connecting":
            self.angle = (self.angle + 8) % 360
            self.update()

    def set_status(self, status):
        self.status = status
        if status == "connecting":
            self.timer.start(30)
        else:
            self.timer.stop()
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        center_x = self.width() / 2
        center_y = self.height() / 2
        
        # Определение цветов в зависимости от статуса
        if self.status == "connected":
            accent_color = QColor("#A3E635")  # Неоновый зеленый
            glow_color = QColor(163, 230, 53, 30)
        elif self.status == "connecting":
            accent_color = QColor("#FFB74D")  # Оранжевый
            glow_color = QColor(255, 183, 77, 20)
        else:
            accent_color = QColor("#707E94")  # Приглушенный серый
            glow_color = QColor(112, 126, 148, 10)

        # Рисуем внешнее свечение (Glow)
        painter.setBrush(QBrush(glow_color))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(10, 10, 140, 140)
        
        # Рисуем фоновый внутренний круг
        painter.setBrush(QBrush(QColor("#1A222B")))
        painter.setPen(QPen(QColor("#24303F"), 2))
        painter.drawEllipse(20, 20, 120, 120)
        
        # Анимация вращения линии при подключении
        if self.status == "connecting":
            pen = QPen(accent_color, 3)
            painter.setPen(pen)
            painter.drawArc(20, 20, 120, 120, self.angle * 16, 90 * 16)
        elif self.status == "connected":
            painter.setPen(QPen(accent_color, 3))
            painter.drawEllipse(20, 20, 120, 120)

        # Отрисовка иконки Щита (Векторный путь)
        path = QPainterPath()
        old_origin_x = 55
        old_origin_y = 52
        
        path.moveTo(old_origin_x + 25, old_origin_y + 5)
        path.lineTo(old_origin_x + 45, old_origin_y + 12)
        path.lineTo(old_origin_x + 45, old_origin_y + 35)
        path.cubicTo(old_origin_x + 45, old_origin_y + 50, old_origin_x + 25, old_origin_y + 62, old_origin_x + 25, old_origin_y + 62)
        path.cubicTo(old_origin_x + 25, old_origin_y + 62, old_origin_x + 5, old_origin_y + 50, old_origin_x + 5, old_origin_y + 35)
        path.lineTo(old_origin_x + 5, old_origin_y + 12)
        path.closeSubpath()
        
        painter.setBrush(QBrush(QColor(accent_color.red(), accent_color.green(), accent_color.blue(), 20)))
        painter.setPen(QPen(accent_color, 3, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPath(path)


class ListEditorWidget(QWidget):
    """Компонент редактора списков доменов"""
    def __init__(self, file_path, title, description, parent=None):
        super().__init__(parent)
        self.file_path = file_path
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(15)
        
        header = QLabel(title)
        header.setStyleSheet("font-size: 20px; font-weight: bold; color: white;")
        desc = QLabel(description)
        desc.setStyleSheet("color: #707E94; font-size: 13px;")
        desc.setWordWrap(True)
        
        layout.addWidget(header)
        layout.addWidget(desc)
        
        # Поле ввода
        self.input_field = QTextEdit()
        self.input_field.setPlaceholderText("Введите домены (каждый с новой строки), например:\nyoutube.com\ndiscord.com")
        self.input_field.setObjectName("editorInput")
        self.input_field.setMaximumHeight(100)
        
        btn_layout = QHBoxLayout()
        self.add_btn = QPushButton("Добавить в список")
        self.add_btn.setObjectName("primaryBtn")
        self.add_btn.clicked.connect(self.add_domains)
        
        self.clear_input_btn = QPushButton("Очистить поле")
        self.clear_input_btn.setObjectName("secondaryBtn")
        self.clear_input_btn.clicked.connect(self.input_field.clear)
        
        btn_layout.addWidget(self.add_btn)
        btn_layout.addWidget(self.clear_input_btn)
        
        layout.addWidget(QLabel("Быстрое добавление:"))
        layout.addWidget(self.input_field)
        layout.addLayout(btn_layout)
        
        # Текущий список
        layout.addWidget(QLabel("Текущее содержимое файла:"))
        self.view_field = QTextEdit()
        self.view_field.setObjectName("editorView")
        layout.addWidget(self.view_field)
        
        actions_layout = QHBoxLayout()
        self.refresh_btn = QPushButton("Обновить")
        self.refresh_btn.setObjectName("secondaryBtn")
        self.refresh_btn.clicked.connect(self.load_file)
        
        self.save_btn = QPushButton("Сохранить изменения")
        self.save_btn.setObjectName("primaryBtn")
        self.save_btn.clicked.connect(self.save_file)
        
        actions_layout.addWidget(self.refresh_btn)
        actions_layout.addStretch()
        actions_layout.addWidget(self.save_btn)
        layout.addLayout(actions_layout)
        
        self.load_file()

    def load_file(self):
        try:
            directory = os.path.dirname(self.file_path)
            if directory and not os.path.exists(directory):
                os.makedirs(directory)
            if os.path.exists(self.file_path):
                with open(self.file_path, 'r', encoding='utf-8') as f:
                    self.view_field.setText(f.read())
            else:
                with open(self.file_path, 'w', encoding='utf-8') as f: pass
                self.view_field.setText("")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", f"Не удалось загрузить файл:\n{str(e)}")

    def add_domains(self):
        text = self.input_field.toPlainText().strip()
        if not text: return
        new_domains = [d.strip() for d in text.split('\n') if d.strip()]
        
        current_text = self.view_field.toPlainText().strip()
        existing = [d.strip() for d in current_text.split('\n') if d.strip()]
        
        added = 0
        for nd in new_domains:
            if nd not in existing:
                existing.append(nd)
                added += 1
                
        self.view_field.setText('\n'.join(existing))
        self.input_field.clear()
        self.save_file()

    def save_file(self):
        try:
            content = self.view_field.toPlainText()
            with open(self.file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            QMessageBox.information(self, "Успех", "Изменения успешно сохранены!")
        except Exception as e:
            QMessageBox.critical(self, "Ошибка", f"Не удалось сохранить файл:\n{str(e)}")


class ModernWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        
        self.settings = QSettings("CrystalDPI", "PremiumConfig")
        
        self.bat_files = {
            "Основная обходная схема (ALT)": "general (ALT).bat",
            "Альтернативный режим 2 (ALT2)": "general (ALT2).bat",
            "Альтернативный режим 3 (ALT3)": "general (ALT3).bat",
            "Модификация пакетов 4 (ALT4)": "general (ALT4).bat",
            "Усиленный обход 5 (ALT5)": "general (ALT5).bat",
            "Усиленный обход 6 (ALT6)": "general (ALT6).bat",
            "Стандартный пресет 7 (ALT7)": "general (ALT7).bat",
            "Стандартный пресет 8 (ALT8)": "general (ALT8).bat",
            "Пресет совместимости 9 (ALT9)": "general (ALT9).bat",
            "Пресет совместимости 10 (ALT10)": "general (ALT10).bat",
            "Резервный метод 11 (ALT11)": "general (ALT11).bat"
        }
        
        self.current_bat_file = list(self.bat_files.values())[0]
        self.process = None
        self.is_connected = False
        self.session_seconds = 0
        
        self.timer_session = QTimer()
        self.timer_session.timeout.connect(self.update_session_time)
        
        self.create_directories()
        self.setup_ui()
        self.setup_tray_icon()
        self.setup_styles()
        self.load_settings()
        
        # Если запуск осуществлен через автозагрузку Windows
        if "--autostart" in sys.argv:
            QTimer.singleShot(1000, self.start_tunnel)

    def create_directories(self):
        for folder in ['bin', 'lists']:
            if not os.path.exists(folder):
                os.makedirs(folder)

    def setup_ui(self):
        self.setWindowTitle("CrystalDPI Premium")
        self.setFixedSize(960, 680)
        
        main_widget = QWidget()
        self.setCentralWidget(main_widget)
        
        main_layout = QHBoxLayout(main_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # ---------------- ЛЕВОЕ МЕНЮ (SIDEBAR) ----------------
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(20, 30, 20, 20)
        sidebar_layout.setSpacing(10)
        
        logo = QLabel("CrystalDPI")
        logo.setObjectName("logo")
        version = QLabel("v3.2.0")
        version.setObjectName("version")
        
        sidebar_layout.addWidget(logo)
        sidebar_layout.addWidget(version)
        sidebar_layout.addSpacing(35)
        
        self.nav_main = QPushButton("   Главная")
        self.nav_main.setCheckable(True)
        self.nav_main.setChecked(True)
        self.nav_main.setObjectName("navBtn")
        
        self.nav_lists = QPushButton("   Списки доменов")
        self.nav_lists.setCheckable(True)
        self.nav_lists.setObjectName("navBtn")
        
        self.nav_info = QPushButton("   О программе")
        self.nav_info.setCheckable(True)
        self.nav_info.setObjectName("navBtn")
        
        self.nav_group = [self.nav_main, self.nav_lists, self.nav_info]
        for btn in self.nav_group:
            btn.clicked.connect(self.on_navigation_changed)
            sidebar_layout.addWidget(btn)
            
        sidebar_layout.addStretch()
        main_layout.addWidget(sidebar)
        
        # ---------------- СТЕК ПАНЕЛЕЙ (STACKED WIDGET) ----------------
        self.stack = QStackedWidget()
        main_layout.addWidget(self.stack)
        
        # 1. ПАНЕЛЬ ГЛАВНАЯ
        page_main = QWidget()
        layout_page_main = QVBoxLayout(page_main)
        layout_page_main.setContentsMargins(35, 25, 35, 35)
        layout_page_main.setSpacing(20)
        
        stats_layout = QHBoxLayout()
        self.stat_up = QLabel("↑ 4.39 KB/s")
        self.stat_up.setObjectName("statLabel")
        self.stat_time = QLabel("00:00")
        self.stat_time.setObjectName("statTime")
        self.stat_down = QLabel("↓ 970 B/s")
        self.stat_down.setObjectName("statLabel")
        
        stats_layout.addWidget(self.stat_up)
        stats_layout.addStretch()
        stats_layout.addWidget(self.stat_time)
        stats_layout.addStretch()
        stats_layout.addWidget(self.stat_down)
        layout_page_main.addLayout(stats_layout)
        layout_page_main.addSpacing(10)
        
        center_layout = QVBoxLayout()
        center_layout.setAlignment(Qt.AlignCenter)
        
        self.connect_btn = ShieldConnectButton()
        self.connect_btn.clicked.connect(self.toggle_connection)
        center_layout.addWidget(self.connect_btn, 0, Qt.AlignCenter)
        
        self.status_title = QLabel("ЗАЩИТА ВЫКЛЮЧЕНА")
        self.status_title.setObjectName("statusTitle")
        self.status_title.setAlignment(Qt.AlignCenter)
        center_layout.addWidget(self.status_title)
        
        self.status_desc = QLabel("Выберите пресет конфигурации ниже и активируйте туннель")
        self.status_desc.setObjectName("statusDesc")
        self.status_desc.setAlignment(Qt.AlignCenter)
        center_layout.addWidget(self.status_desc)
        
        layout_page_main.addLayout(center_layout)
        layout_page_main.addStretch()
        
        # Карточка текущей конфигурации
        config_card = QFrame()
        config_card.setObjectName("configCard")
        config_card_layout = QVBoxLayout(config_card)
        config_card_layout.setContentsMargins(20, 15, 20, 15)
        config_card_layout.setSpacing(12)
        
        cc_header = QLabel("ТЕКУЩАЯ КОНФИГУРАЦИЯ winws")
        cc_header.setStyleSheet("font-size: 11px; font-weight: bold; color: #707E94; letter-spacing: 1px;")
        
        cc_body = QHBoxLayout()
        self.config_combo = QComboBox()
        self.config_combo.setObjectName("configCombo")
        for display_name, filename in self.bat_files.items():
            self.config_combo.addItem(display_name, filename)
        self.config_combo.currentIndexChanged.connect(self.on_config_changed)
        cc_body.addWidget(self.config_combo)
        
        # Опция добавления стратегии в автозагрузку ОС
        self.autostart_check = QCheckBox("Запускать автоматически при старте Windows (в трее)")
        self.autostart_check.setObjectName("autostartCheck")
        self.autostart_check.setCursor(Qt.PointingHandCursor)
        self.autostart_check.stateChanged.connect(self.on_autostart_changed)
        
        config_card_layout.addWidget(cc_header)
        config_card_layout.addLayout(cc_body)
        config_card_layout.addWidget(self.autostart_check)
        layout_page_main.addWidget(config_card)
        
        self.stack.addWidget(page_main)
        
        # 2. ПАНЕЛЬ РЕДАКТОРА СПИСКОВ
        page_lists = QWidget()
        layout_page_lists = QVBoxLayout(page_lists)
        layout_page_lists.setContentsMargins(35, 30, 35, 30)
        
        sub_tab_layout = QHBoxLayout()
        self.btn_sub_general = QPushButton("Основной список")
        self.btn_sub_general.setCheckable(True)
        self.btn_sub_general.setChecked(True)
        self.btn_sub_general.setObjectName("subTabBtn")
        
        self.btn_sub_exclude = QPushButton("Список исключений")
        self.btn_sub_exclude.setCheckable(True)
        self.btn_sub_exclude.setObjectName("subTabBtn")
        
        self.sub_group = [self.btn_sub_general, self.btn_sub_exclude]
        self.btn_sub_general.clicked.connect(self.toggle_sub_tab)
        self.btn_sub_exclude.clicked.connect(self.toggle_sub_tab)
        
        sub_tab_layout.addWidget(self.btn_sub_general)
        sub_tab_layout.addWidget(self.btn_sub_exclude)
        sub_tab_layout.addStretch()
        layout_page_lists.addLayout(sub_tab_layout)
        
        self.list_stack = QStackedWidget()
        self.editor_general = ListEditorWidget("lists/list-general.txt", "Основной список", "Домены, которые будут направляться через проксирующие алгоритмы winws.exe.")
        self.editor_exclude = ListEditorWidget("lists/list-exclude.txt", "Исключения", "Домены, которые будут обрабатываться напрямую в обход любых модификаций пакетов.")
        
        self.list_stack.addWidget(self.editor_general)
        self.list_stack.addWidget(self.editor_exclude)
        layout_page_lists.addWidget(self.list_stack)
        
        self.stack.addWidget(page_lists)
        
        # 3. ПАНЕЛЬ О ПРОГРАММЕ
        page_info = QWidget()
        layout_page_info = QVBoxLayout(page_info)
        layout_page_info.setContentsMargins(35, 30, 35, 30)
        
        info_title = QLabel("CrystalDPI Wrapper")
        info_title.setStyleSheet("font-size: 22px; font-weight: bold; color: white;")
        
        info_text = QLabel(
            "Графическая оболочка (GUI), разработанная специально для эффективного управления "
            "модификатором пакетов 'zapret-discord-youtube'.\n\n"
            "Программа позволяет в один клик переключать предустановленные параметры обхода DPI, "
            "редактировать локальные списки сайтов, предотвращая появление консольных окон.\n\n"
            "Автор графического интерфейса: Saveliy\n"
            "Базовый бинарный софт: flowseal & bol-van."
        )
        info_text.setWordWrap(True)
        info_text.setStyleSheet("color: #94A3B8; font-size: 14px; line-height: 22px;")
        
        layout_page_info.addWidget(info_title)
        layout_page_info.addSpacing(15)
        layout_page_info.addWidget(info_text)
        layout_page_info.addStretch()
        
        self.stack.addWidget(page_info)

    def setup_tray_icon(self):
        """Инициализация работы трея для незаметной автозагрузки"""
        self.tray_icon = QSystemTrayIcon(self)
        
        # Динамическое рисование минималистичной иконки, чтобы избежать ошибок отсутствия ассетов
        pixmap = QPixmap(16, 16)
        pixmap.fill(Qt.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QBrush(QColor("#A3E635")))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(2, 2, 12, 12)
        painter.end()
        
        self.tray_icon.setIcon(QIcon(pixmap))
        self.tray_icon.setToolTip("CrystalDPI Premium")
        
        tray_menu = QMenu()
        show_action = tray_menu.addAction("Открыть интерфейс")
        show_action.triggered.connect(self.show_window)
        
        self.toggle_action = tray_menu.addAction("Включить обход")
        self.toggle_action.triggered.connect(self.toggle_connection)
        
        tray_menu.addSeparator()
        exit_action = tray_menu.addAction("Полный выход")
        exit_action.triggered.connect(QApplication.instance().quit)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.on_tray_activated)
        self.tray_icon.show()

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            if self.isHidden() or self.isMinimized():
                self.show_window()
            else:
                self.hide()

    def show_window(self):
        self.showNormal()
        self.activateWindow()

    def changeEvent(self, event):
        """Перехват сворачивания окна для скрытия в системный трей"""
        if event.type() == event.WindowStateChange and self.isMinimized():
            QTimer.singleShot(0, self.hide)
            self.tray_icon.showMessage(
                "CrystalDPI Premium", 
                "Приложение свернуто в фоновый режим.",
                QSystemTrayIcon.Information, 
                1500
            )
        super().changeEvent(event)

    def load_settings(self):
        """Загрузка сохраненных параметров конфигурации"""
        saved_preset = self.settings.value("current_preset", "")
        if saved_preset:
            index = self.config_combo.findData(saved_preset)
            if index != -1:
                self.config_combo.setCurrentIndex(index)
                self.current_bat_file = saved_preset
                
        is_autostart = self.settings.value("autostart", "false") == "true"
        self.autostart_check.setChecked(is_autostart)

    def on_autostart_changed(self, state):
        enabled = (state == Qt.Checked)
        self.settings.setValue("autostart", "true" if enabled else "false")
        self.update_windows_registry(enabled)

    def update_windows_registry(self, enabled):
        """Запись или удаление параметров запуска из реестра Windows CurrentVersion\Run"""
        if sys.platform != "win32": return
        import winreg
        
        key_path = r"Software\Microsoft\Windows\CurrentVersion\Run"
        try:
            key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_SET_VALUE)
            if enabled:
                # Определение корректного пути к запущенному модулю/скомпилированному exe
                if getattr(sys, 'frozen', False):
                    app_path = sys.executable
                else:
                    app_path = os.path.abspath(sys.argv[0])
                
                # Добавление аргумента --autostart для тихого запуска
                reg_value = f'"{app_path}" --autostart'
                winreg.SetValueEx(key, "CrystalDPI", 0, winreg.REG_SZ, reg_value)
            else:
                try:
                    winreg.DeleteValue(key, "CrystalDPI")
                except FileNotFoundError: pass
            winreg.CloseKey(key)
        except Exception as e:
            QMessageBox.warning(self, "Реестр ОС", f"Не удалось обновить автозагрузку системы:\n{str(e)}")

    def on_navigation_changed(self):
        sender = self.sender()
        for btn in self.nav_group:
            btn.setChecked(btn == sender)
            
        if sender == self.nav_main:
            self.stack.setCurrentIndex(0)
        elif sender == self.nav_lists:
            self.stack.setCurrentIndex(1)
        elif sender == self.nav_info:
            self.stack.setCurrentIndex(2)

    def toggle_sub_tab(self):
        sender = self.sender()
        for btn in self.sub_group:
            btn.setChecked(btn == sender)
        if sender == self.btn_sub_general:
            self.list_stack.setCurrentIndex(0)
        else:
            self.list_stack.setCurrentIndex(1)

    def on_config_changed(self, index):
        self.current_bat_file = self.config_combo.currentData()
        self.settings.setValue("current_preset", self.current_bat_file)
        if self.is_connected:
            self.stop_tunnel()
            self.start_tunnel()

    def toggle_connection(self):
        if not self.is_connected:
            self.start_tunnel()
        else:
            self.stop_tunnel()

    def start_tunnel(self):
        self.connect_btn.set_status("connecting")
        self.status_title.setText("УСТАНОВКА СОЕДИНЕНИЯ...")
        self.config_combo.setEnabled(False)
        QTimer.singleShot(1200, self.finalize_tunnel_start)

    def finalize_tunnel_start(self):
        try:
            if not os.path.exists(self.current_bat_file):
                raise FileNotFoundError(f"Файл {self.current_bat_file} отсутствует в корне приложения.")
                
            bat_path = os.path.abspath(self.current_bat_file)
            bat_dir = os.path.dirname(bat_path)
            
            self.process = subprocess.Popen(
                f'cmd /c "{bat_path}"',
                shell=True,
                cwd=bat_dir,
                creationflags=0x08000000  # CREATE_NO_WINDOW
            )
            
            self.is_connected = True
            self.connect_btn.set_status("connected")
            self.toggle_action.setText("Выключить обход")
            self.status_title.setText("ПОДКЛЮЧЕНО")
            self.status_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #A3E635; letter-spacing: 2px;")
            self.status_desc.setText(f"Активен пресет: {self.config_combo.currentText()}")
            
            self.session_seconds = 0
            self.stat_time.setText("00:00")
            self.timer_session.start(1000)
            
        except Exception as e:
            self.is_connected = False
            self.connect_btn.set_status("disconnected")
            self.status_title.setText("ОШИБКА ЗАПУСКА")
            self.status_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #EF4444; letter-spacing: 2px;")
            self.config_combo.setEnabled(True)
            QMessageBox.critical(self, "Критическая ошибка", f"Не удалось запустить выбранный сценарий:\n{str(e)}")

    def stop_tunnel(self):
        self.timer_session.stop()
        self.kill_winws_process()
        
        if self.process:
            try:
                subprocess.run(f'taskkill /F /T /PID {self.process.pid}', shell=True, capture_output=True)
            except: pass
            self.process = None
            
        self.is_connected = False
        self.connect_btn.set_status("disconnected")
        self.toggle_action.setText("Включить обход")
        self.status_title.setText("ЗАЩИТА ВЫКЛЮЧЕНА")
        self.status_title.setStyleSheet("font-size: 16px; font-weight: bold; color: #707E94; letter-spacing: 2px;")
        self.status_desc.setText("Выберите пресет конфигурации ниже и активируйте туннель")
        self.stat_time.setText("00:00")
        self.config_combo.setEnabled(True)

    def kill_winws_process(self):
        try:
            subprocess.run('taskkill /F /IM winws.exe', shell=True, capture_output=True)
            subprocess.run('taskkill /F /IM cmd.exe', shell=True, capture_output=True)
        except: pass

    def update_session_time(self):
        self.session_seconds += 1
        mins = self.session_seconds // 60
        secs = self.session_seconds % 60
        self.stat_time.setText(f"{mins:02d}:{secs:02d}")

    def closeEvent(self, event):
        if self.is_connected:
            self.stop_tunnel()
        event.accept()

    def setup_styles(self):
        self.setStyleSheet("""
            QMainWindow {
                background-color: #0F1318;
            }
            
            /* Боковая панель */
            #sidebar {
                background-color: #151A22;
                border-right: 1px solid #1E2631;
            }
            
            #logo {
                font-family: 'Segoe UI';
                font-size: 22px;
                font-weight: 800;
                color: #A3E635;
            }
            
            #version {
                font-size: 11px;
                color: #4F5E75;
                font-weight: bold;
            }
            
            /* Кнопки навигации */
            #navBtn {
                background: transparent;
                border: none;
                color: #707E94;
                font-size: 14px;
                font-weight: bold;
                text-align: left;
                padding: 12px 15px;
                border-radius: 8px;
            }
            
            #navBtn:hover {
                background-color: #1E2631;
                color: white;
            }
            
            #navBtn:checked {
                background-color: #A3E635;
                color: #0F1318;
            }
            
            /* Статистика */
            #statLabel {
                color: #4F5E75;
                font-size: 13px;
                font-weight: bold;
            }
            
            #statTime {
                color: white;
                font-size: 15px;
                font-weight: bold;
                background-color: #151A22;
                padding: 4px 14px;
                border-radius: 12px;
                border: 1px solid #1E2631;
            }
            
            /* Тексты состояний */
            #statusTitle {
                font-size: 16px;
                font-weight: bold;
                color: #707E94;
                letter-spacing: 2px;
                margin-top: 15px;
            }
            
            #statusDesc {
                font-size: 12px;
                color: #4F5E75;
            }
            
            /* Серверная карточка */
            #configCard {
                background-color: #151A22;
                border: 1px solid #1E2631;
                border-radius: 12px;
            }
            
            #configCombo {
                background-color: #1C232E;
                border: 1px solid #283343;
                border-radius: 6px;
                padding: 10px 15px;
                color: white;
                font-size: 13px;
                font-weight: bold;
                min-width: 300px;
            }
            
            #configCombo::drop-down {
                border: none;
                width: 30px;
            }
            
            #configCombo QAbstractItemView {
                background-color: #1C232E;
                color: #94A3B8;
                selection-background-color: #A3E635;
                selection-color: #0F1318;
                border: 1px solid #283343;
            }
            
            /* Чекбокс автозагрузки */
            #autostartCheck {
                color: #707E94;
                font-size: 12px;
                font-weight: bold;
                margin-top: 5px;
            }
            #autostartCheck::indicator {
                width: 16px;
                height: 16px;
                border: 1px solid #24303F;
                border-radius: 4px;
                background-color: #1C232E;
            }
            #autostartCheck::indicator:hover {
                border-color: #A3E635;
            }
            #autostartCheck::indicator:checked {
                background-color: #A3E635;
                border-color: #A3E635;
            }
            
            /* Под-вкладки списков */
            #subTabBtn {
                background-color: #151A22;
                border: 1px solid #1E2631;
                color: #707E94;
                padding: 8px 16px;
                border-radius: 6px;
                font-size: 12px;
                font-weight: bold;
                margin-right: 8px;
            }
            
            #subTabBtn:hover {
                color: white;
                background-color: #1C232E;
            }
            
            #subTabBtn:checked {
                background-color: #1C232E;
                border-color: #A3E635;
                color: #A3E635;
            }
            
            /* Поля ввода */
            #editorInput, #editorView {
                background-color: #151A22;
                border: 1px solid #1E2631;
                border-radius: 8px;
                color: #E2E8F0;
                font-family: 'Consolas', monospace;
                font-size: 12px;
                padding: 10px;
            }
            
            #editorInput:focus, #editorView:focus {
                border-color: #A3E635;
            }
            
            QLabel {
                color: #94A3B8;
                font-size: 13px;
                font-weight: bold;
            }
            
            /* Кнопки действий */
            #primaryBtn {
                background-color: #A3E635;
                color: #0F1318;
                font-weight: bold;
                padding: 8px 18px;
                border-radius: 6px;
                border: none;
            }
            #primaryBtn:hover {
                background-color: #B4F04D;
            }
            
            #secondaryBtn {
                background-color: #151A22;
                border: 1px solid #1E2631;
                color: #94A3B8;
                font-weight: bold;
                padding: 8px 18px;
                border-radius: 6px;
            }
            #secondaryBtn:hover {
                color: white;
                background-color: #1C232E;
            }
        """)


def main():
    app = QApplication(sys.argv)
    app.setStyle('Fusion')
    
    # Отключение автоматического закрытия приложения, если главное окно скрыто
    app.setQuitOnLastWindowClosed(False)
    
    window = ModernWindow()
    
    # Если запуск из автозагрузки, оставляем интерфейс скрытым
    if "--autostart" not in sys.argv:
        window.show()
        
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()

"""
Оптимизированный сборщик EXE для нового интерфейса CrystalDPI с поддержкой кастомной иконки
"""
import sys
import os
import subprocess
import shutil

def check_dependencies():
    print("Проверка окружения...")
    for lib in ["PyQt5", "pyinstaller"]:
        try:
            __import__(lib)
            print(f"✓ {lib} найден")
        except ImportError:
            print(f"Установка {lib}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", lib])

def build_exe():
    print("\nЗапуск компиляции PyInstaller...")
    
    datas = [
        ('lists', 'lists'),
        ('bin', 'bin')
    ]
    
    for file in os.listdir('.'):
        if file.endswith('.bat'):
            datas.append((file, '.'))
            print(f"В сборку добавлен конфигурационный скрипт: {file}")

    icon_name = "icon.ico"
    
    cmd = [
        "pyinstaller",
        "--onefile",
        "--windowed",
        "--name=CrystalDPI",
        "--clean",
        "--noconfirm",
    ]
    
    if os.path.exists(icon_name):
        cmd.append(f"--icon={icon_name}")
        print(f"✓ Иконка '{icon_name}' успешно подключена к параметрам сборки.")
    else:
        print(f"⚠ Внимание: Файл '{icon_name}' не найден в папке. Сборка будет выполнена со стандартной иконкой Windows.")

    cmd.append("app.py")

    for src, dst in datas:
        cmd.extend(["--add-data", f"{src}{os.path.pathsep}{dst}"])

    try:
        subprocess.run(cmd, check=True)
        print("\n✓ Сборка завершена!")
        
        if os.path.exists(os.path.join("dist", "CrystalDPI.exe")):
            shutil.copy2(os.path.join("dist", "CrystalDPI.exe"), "CrystalDPI.exe")
            print("✓ Исполняемый файл скопирован в корневую директорию проекта.")
    except Exception as e:
        print(f"✗ Ошибка сборки: {e}")

def cleanup():
    print("\nОчистка временных файлов сборщика...")
    for path in ["build", "CrystalDPI.spec"]:
        if os.path.exists(path):
            if os.path.isdir(path): shutil.rmtree(path)
            else: os.remove(path)
            print(f"✓ Удалено: {path}")

def main_builder():
    print("=" * 60)
    print(" Сборщик EXE компиляций | CrystalDPI Premium ")
    print("=" * 60)
    check_dependencies()
    build_exe()
    cleanup()
    print("\nГотово! Запускайте 'CrystalDPI.exe' из текущей папки.")

if __name__ == "__main__" and "pyinstaller" not in sys.argv[0]:
    # Запускаем сборщик, только если этот файл вызван напрямую для компиляции
    pass
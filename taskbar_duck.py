import sys
import os
import json
import ctypes
import random
import datetime
import winreg
from typing import List, Optional

from PySide6.QtWidgets import (
    QApplication,
    QSystemTrayIcon,
    QMenu,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QComboBox,
    QSlider,
    QSpinBox,
    QCheckBox,
    QPushButton,
    QGroupBox,
    QFileDialog,
    QMessageBox,
    QListWidget,
    QListWidgetItem,
    QTabWidget,
    QFormLayout,
    QTimeEdit,
    QListView,
    QDialog,
)
from PySide6.QtGui import QIcon, QImage, QPixmap, QMovie, QPalette, QColor
from PySide6.QtCore import Qt, QTimer, QSize, Signal, QObject, QTime, QPoint


USER32 = ctypes.windll.user32
APP_NAME = "TaskbarDuck"
RUN_KEY = r"Software\\Microsoft\\Windows\\CurrentVersion\\Run"


def resource_path(relative_path: str) -> str:
    """Get absolute path to bundled resources for dev or frozen builds."""
    if hasattr(sys, "_MEIPASS"):
        return os.path.join(sys._MEIPASS, relative_path)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), relative_path)


def get_gifs_folder() -> str:
    return resource_path("gifs")


def get_settings_path() -> str:
    return resource_path("settings.json")


class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def get_cursor_pos() -> tuple[int, int]:
    pt = POINT()
    USER32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


DEFAULT_SETTINGS = {
    "pet": "duck.gif",
    "additional_pets": [],
    "animation_speed": 100,
    "mouse_sensitivity": 3,
    "idle_timeout": 10,
    "speed_multiplier": 12,
    "min_speed": 80,
    "max_speed": 300,
    "interaction_mode": "mouse_speed",
    "icon_size": 64,
    "always_animate": False,
    "click_interactions": True,
    "random_messages_enabled": True,
    "random_message_interval_min": 5,
    "random_message_interval_max": 15,
    "scheduled_breaks_enabled": True,
    "scheduled_break_interval": 60,
    "activity_tracker_enabled": True,
    "activity_goal": 5000,
    "activity_history": {},
    "day_night_mode_enabled": False,
    "day_pet": "duck.gif",
    "night_pet": "duck_sleep.gif",
    "day_start": "07:00",
    "night_start": "21:00",
    "mini_games_enabled": True,
    "startup_enabled": False,
    "theme": "auto",
    "desktop_pet_mode": False,
    "desktop_pet_size": 160,
    "desktop_pet_speed": 6,
}


RANDOM_MESSAGES = [
    "Remember to stretch those wrists!",
    "Hydrate check – quack responsibly.",
    "You moved the mouse {steps} units today!",
    "Blink break! Your eyes will thank you.",
    "Time for a tiny desk dance?",
    "Duck approves of your workflow.",
    "Maybe it's snack o'clock?",
]


class ActivityTracker:
    """Tracks and stores mouse movement stats."""

    def __init__(self, history: Optional[dict] = None):
        self.history = history or {}
        self.current_date = datetime.date.today().isoformat()
        self.history.setdefault(self.current_date, 0)

    def add_movement(self, delta: int) -> None:
        self._ensure_today()
        self.history[self.current_date] += delta

    def _ensure_today(self) -> None:
        today = datetime.date.today().isoformat()
        if today != self.current_date:
            self.current_date = today
            self.history.setdefault(self.current_date, 0)

    def today_total(self) -> int:
        self._ensure_today()
        return self.history.get(self.current_date, 0)

    def streak(self, days: int = 7) -> List[int]:
        values = []
        for i in range(days):
            day = (datetime.date.today() - datetime.timedelta(days=i)).isoformat()
            values.append(self.history.get(day, 0))
        return list(reversed(values))


class MiniGameWindow(QDialog):
    """Quick click-speed mini game."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("Duck Dash")
        self.setFixedSize(320, 220)
        self.setWindowFlags(Qt.Window | Qt.WindowCloseButtonHint)

        self.score = 0
        self.time_left = 15

        layout = QVBoxLayout(self)
        self.info_label = QLabel("Click the button as fast as you can!")
        self.info_label.setWordWrap(True)
        layout.addWidget(self.info_label)

        self.timer_label = QLabel("Time: 15s")
        self.timer_label.setAlignment(Qt.AlignCenter)
        font = self.timer_label.font()
        font.setPointSize(16)
        self.timer_label.setFont(font)
        layout.addWidget(self.timer_label)

        self.click_button = QPushButton("Catch the duck")
        self.click_button.setEnabled(False)
        self.click_button.clicked.connect(self.register_click)
        layout.addWidget(self.click_button)

        self.start_button = QPushButton("Start Game")
        self.start_button.clicked.connect(self.toggle_game)
        layout.addWidget(self.start_button)

        self.game_timer = QTimer(self)
        self.game_timer.timeout.connect(self.tick)

    def toggle_game(self):
        if self.game_timer.isActive():
            self.game_timer.stop()
            self.click_button.setEnabled(False)
            self.start_button.setText("Start Game")
            self.info_label.setText(f"Final score: {self.score} clicks")
        else:
            self.score = 0
            self.time_left = 15
            self.timer_label.setText("Time: 15s")
            self.info_label.setText("Go! Click the button.")
            self.click_button.setEnabled(True)
            self.start_button.setText("Stop Game")
            self.game_timer.start(1000)

    def tick(self):
        self.time_left -= 1
        self.timer_label.setText(f"Time: {self.time_left}s")
        if self.time_left <= 0:
            self.game_timer.stop()
            self.click_button.setEnabled(False)
            self.start_button.setText("Start Game")
            self.info_label.setText(f"Quacktastic! Score: {self.score}")

    def register_click(self):
        if self.click_button.isEnabled():
            self.score += 1
            self.info_label.setText(f"Score: {self.score}")


class DesktopPetWindow(QWidget):
    """Frameless roaming pet for the desktop."""

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setAttribute(Qt.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WA_ShowWithoutActivating)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.label = QLabel()
        layout.addWidget(self.label)

        self.movie = None
        self.speed = 5
        self.direction = QPoint(3, 3)
        self.move_timer = QTimer(self)
        self.move_timer.timeout.connect(self.walk)

    def use_settings(self, settings: dict) -> None:
        self.speed = settings.get("desktop_pet_speed", 6)
        size = settings.get("desktop_pet_size", 160)
        pet_file = settings.get("pet", "duck.gif")
        gif_path = os.path.join(get_gifs_folder(), pet_file)
        if not os.path.exists(gif_path):
            return
        if self.movie:
            self.movie.stop()
        self.movie = QMovie(gif_path)
        self.movie.setScaledSize(QSize(size, size))
        self.label.setMovie(self.movie)
        self.movie.start()
        self.resize(size, size)
        self.direction = QPoint(self.speed, self.speed)
        self.move_timer.start(40)
        screen = QApplication.primaryScreen().availableGeometry()
        rand_x = random.randint(screen.left(), max(screen.left(), screen.right() - size))
        rand_y = random.randint(screen.top(), max(screen.top(), screen.bottom() - size))
        self.move(rand_x, rand_y)
        self.show()

    def walk(self):
        screen = QApplication.primaryScreen().availableGeometry()
        pos = self.pos()
        size = self.size()
        next_x = pos.x() + self.direction.x()
        next_y = pos.y() + self.direction.y()
        if next_x <= screen.left() or next_x + size.width() >= screen.right():
            self.direction.setX(-self.direction.x())
        if next_y <= screen.top() or next_y + size.height() >= screen.bottom():
            self.direction.setY(-self.direction.y())
        self.move(pos + self.direction)


class SettingsWindow(QWidget):
    """Centralized settings UI with tabs."""

    settings_changed = Signal(dict)

    def __init__(self, current_settings: dict):
        super().__init__()
        self.settings = current_settings.copy()
        self.setWindowTitle("🐾 Taskbar Pet Settings")
        self.setFixedSize(520, 620)
        self.setWindowFlags(Qt.Window | Qt.WindowCloseButtonHint)

        main_layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        main_layout.addWidget(self.tabs)

        self.pet_tab = QWidget()
        self.behavior_tab = QWidget()
        self.wellness_tab = QWidget()
        self.appearance_tab = QWidget()

        self.tabs.addTab(self.pet_tab, "Pet")
        self.tabs.addTab(self.behavior_tab, "Behavior")
        self.tabs.addTab(self.wellness_tab, "Wellness")
        self.tabs.addTab(self.appearance_tab, "Appearance")

        self._build_pet_tab()
        self._build_behavior_tab()
        self._build_wellness_tab()
        self._build_appearance_tab()

        # Populate GIF lists after all widgets (including day/night combos) exist
        self.load_available_pets()

        btn_layout = QHBoxLayout()
        reset_btn = QPushButton("🔄 Reset")
        reset_btn.clicked.connect(self.reset_to_defaults)
        btn_layout.addWidget(reset_btn)
        btn_layout.addStretch()
        apply_btn = QPushButton("✅ Apply")
        apply_btn.clicked.connect(self.apply_settings)
        apply_btn.setDefault(True)
        btn_layout.addWidget(apply_btn)
        save_btn = QPushButton("💾 Save & Close")
        save_btn.clicked.connect(self.save_and_close)
        btn_layout.addWidget(save_btn)
        main_layout.addLayout(btn_layout)

        self.load_settings_to_ui()
        self.apply_theme(self.settings.get("theme", "auto"))

    # ------------------------------------------------------------------
    # Pet tab

    def _build_pet_tab(self):
        layout = QVBoxLayout(self.pet_tab)
        layout.setSpacing(8)

        pet_group = QGroupBox("🎨 Pet Selection")
        pet_layout = QVBoxLayout(pet_group)
        self.pet_list = QListWidget()
        self.pet_list.setIconSize(QSize(48, 48))
        self.pet_list.setViewMode(QListView.ListMode)
        self.pet_list.setMinimumHeight(140)
        self.pet_list.currentItemChanged.connect(self.on_pet_changed)
        pet_layout.addWidget(self.pet_list)

        add_pet_btn = QPushButton("➕ Add Custom Pet")
        add_pet_btn.clicked.connect(self.add_custom_pet)
        pet_layout.addWidget(add_pet_btn)
        layout.addWidget(pet_group)

        speed_group = QGroupBox("⚡ Animation Speed")
        speed_layout = QVBoxLayout(speed_group)
        base_speed_layout = QHBoxLayout()
        base_speed_layout.addWidget(QLabel("Base Speed:"))
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(50, 200)
        self.speed_slider.valueChanged.connect(self.on_speed_changed)
        base_speed_layout.addWidget(self.speed_slider)
        self.speed_label = QLabel("100%")
        self.speed_label.setFixedWidth(50)
        base_speed_layout.addWidget(self.speed_label)
        speed_layout.addLayout(base_speed_layout)

        range_layout = QHBoxLayout()
        range_layout.addWidget(QLabel("Min:"))
        self.min_speed_spin = QSpinBox()
        self.min_speed_spin.setRange(20, 200)
        range_layout.addWidget(self.min_speed_spin)
        range_layout.addWidget(QLabel("Max:"))
        self.max_speed_spin = QSpinBox()
        self.max_speed_spin.setRange(100, 600)
        range_layout.addWidget(self.max_speed_spin)
        speed_layout.addLayout(range_layout)
        layout.addWidget(speed_group)

        interact_group = QGroupBox("🖱️ Interaction Mode")
        interact_layout = QVBoxLayout(interact_group)
        self.interaction_combo = QComboBox()
        self.interaction_combo.addItems([
            "React to Mouse Speed",
            "Constant Animation",
            "Always Animated",
        ])
        interact_layout.addWidget(self.interaction_combo)

        sens_layout = QHBoxLayout()
        sens_layout.addWidget(QLabel("Mouse Sensitivity:"))
        self.sensitivity_slider = QSlider(Qt.Horizontal)
        self.sensitivity_slider.setRange(1, 20)
        self.sensitivity_slider.valueChanged.connect(
            lambda v: self.sens_label.setText(str(v))
        )
        sens_layout.addWidget(self.sensitivity_slider)
        self.sens_label = QLabel("3")
        self.sens_label.setFixedWidth(25)
        sens_layout.addWidget(self.sens_label)
        interact_layout.addLayout(sens_layout)

        idle_layout = QHBoxLayout()
        idle_layout.addWidget(QLabel("Idle Timeout (frames):"))
        self.idle_spin = QSpinBox()
        self.idle_spin.setRange(1, 200)
        idle_layout.addWidget(self.idle_spin)
        interact_layout.addLayout(idle_layout)

        mult_layout = QHBoxLayout()
        mult_layout.addWidget(QLabel("Speed Multiplier:"))
        self.multiplier_slider = QSlider(Qt.Horizontal)
        self.multiplier_slider.setRange(1, 30)
        self.multiplier_slider.valueChanged.connect(
            lambda v: self.mult_label.setText(str(v))
        )
        mult_layout.addWidget(self.multiplier_slider)
        self.mult_label = QLabel("12")
        self.mult_label.setFixedWidth(25)
        mult_layout.addWidget(self.mult_label)
        interact_layout.addLayout(mult_layout)
        layout.addWidget(interact_group)

        display_group = QGroupBox("🖥️ Display")
        display_layout = QHBoxLayout(display_group)
        display_layout.addWidget(QLabel("Icon Size:"))
        self.size_combo = QComboBox()
        for size in ["32", "48", "64", "96", "128"]:
            self.size_combo.addItem(size)
        display_layout.addWidget(self.size_combo)
        layout.addWidget(display_group)

        companion_group = QGroupBox("👥 Companions")
        comp_layout = QVBoxLayout(companion_group)
        self.companion_list = QListWidget()
        self.companion_list.setSelectionMode(QListWidget.SingleSelection)
        comp_layout.addWidget(self.companion_list)
        comp_btns = QHBoxLayout()
        add_comp_btn = QPushButton("Add Companion")
        add_comp_btn.clicked.connect(self.add_companion)
        comp_btns.addWidget(add_comp_btn)
        remove_comp_btn = QPushButton("Remove Selected")
        remove_comp_btn.clicked.connect(self.remove_companion)
        comp_btns.addWidget(remove_comp_btn)
        comp_layout.addLayout(comp_btns)
        layout.addWidget(companion_group)
        layout.addStretch()

    # ------------------------------------------------------------------
    # Behavior tab

    def _build_behavior_tab(self):
        layout = QVBoxLayout(self.behavior_tab)
        layout.setSpacing(10)

        click_group = QGroupBox("🖱️ Click Interactions")
        click_layout = QVBoxLayout(click_group)
        self.click_interaction_box = QCheckBox("Enable fun click reactions")
        click_layout.addWidget(self.click_interaction_box)
        layout.addWidget(click_group)

        random_group = QGroupBox("💬 Random Messages")
        random_layout = QVBoxLayout(random_group)
        self.random_messages_box = QCheckBox("Show surprise tooltips")
        random_layout.addWidget(self.random_messages_box)
        interval_layout = QHBoxLayout()
        interval_layout.addWidget(QLabel("Every"))
        self.random_min_spin = QSpinBox()
        self.random_min_spin.setRange(1, 120)
        interval_layout.addWidget(self.random_min_spin)
        interval_layout.addWidget(QLabel("to"))
        self.random_max_spin = QSpinBox()
        self.random_max_spin.setRange(1, 180)
        interval_layout.addWidget(self.random_max_spin)
        interval_layout.addWidget(QLabel("minutes"))
        random_layout.addLayout(interval_layout)
        layout.addWidget(random_group)

        daynight_group = QGroupBox("🌙 Day / Night Mode")
        dn_layout = QFormLayout(daynight_group)
        self.day_night_box = QCheckBox("Enable time-based pets")
        dn_layout.addRow(self.day_night_box)
        self.day_pet_combo = QComboBox()
        self.night_pet_combo = QComboBox()
        dn_layout.addRow("Day Pet", self.day_pet_combo)
        dn_layout.addRow("Night Pet", self.night_pet_combo)
        self.day_time_edit = QTimeEdit()
        self.day_time_edit.setDisplayFormat("HH:mm")
        self.night_time_edit = QTimeEdit()
        self.night_time_edit.setDisplayFormat("HH:mm")
        dn_layout.addRow("Day Starts", self.day_time_edit)
        dn_layout.addRow("Night Starts", self.night_time_edit)
        layout.addWidget(daynight_group)

        desktop_group = QGroupBox("📍 Desktop Pet")
        desktop_layout = QFormLayout(desktop_group)
        self.desktop_mode_box = QCheckBox("Let the pet roam the desktop")
        desktop_layout.addRow(self.desktop_mode_box)
        self.desktop_size_spin = QSpinBox()
        self.desktop_size_spin.setRange(64, 256)
        desktop_layout.addRow("Size", self.desktop_size_spin)
        self.desktop_speed_spin = QSpinBox()
        self.desktop_speed_spin.setRange(1, 20)
        desktop_layout.addRow("Speed", self.desktop_speed_spin)
        layout.addWidget(desktop_group)
        layout.addStretch()

    # ------------------------------------------------------------------
    # Wellness tab

    def _build_wellness_tab(self):
        layout = QVBoxLayout(self.wellness_tab)
        layout.setSpacing(10)

        break_group = QGroupBox("⏰ Break Reminders")
        break_layout = QHBoxLayout(break_group)
        self.breaks_box = QCheckBox("Remind me to take breaks")
        break_layout.addWidget(self.breaks_box)
        break_layout.addStretch()
        break_layout.addWidget(QLabel("Every"))
        self.break_interval_spin = QSpinBox()
        self.break_interval_spin.setRange(10, 240)
        break_layout.addWidget(self.break_interval_spin)
        break_layout.addWidget(QLabel("min"))
        layout.addWidget(break_group)

        activity_group = QGroupBox("📊 Activity Tracker")
        activity_layout = QVBoxLayout(activity_group)
        self.activity_box = QCheckBox("Track daily mouse movement")
        activity_layout.addWidget(self.activity_box)
        goal_layout = QHBoxLayout()
        goal_layout.addWidget(QLabel("Daily goal (units):"))
        self.activity_goal_spin = QSpinBox()
        self.activity_goal_spin.setRange(500, 50000)
        goal_layout.addWidget(self.activity_goal_spin)
        activity_layout.addLayout(goal_layout)
        layout.addWidget(activity_group)

        mini_group = QGroupBox("🎮 Mini Games")
        mini_layout = QVBoxLayout(mini_group)
        self.mini_game_box = QCheckBox("Allow tray mini games")
        mini_layout.addWidget(self.mini_game_box)
        layout.addWidget(mini_group)
        layout.addStretch()

    # ------------------------------------------------------------------
    # Appearance tab

    def _build_appearance_tab(self):
        layout = QVBoxLayout(self.appearance_tab)
        layout.setSpacing(10)
        theme_group = QGroupBox("🎨 Theme")
        theme_layout = QHBoxLayout(theme_group)
        theme_layout.addWidget(QLabel("Settings Theme:"))
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["auto", "light", "dark"])
        theme_layout.addWidget(self.theme_combo)
        layout.addWidget(theme_group)

        startup_group = QGroupBox("🚀 Startup")
        startup_layout = QVBoxLayout(startup_group)
        self.startup_box = QCheckBox("Launch with Windows login")
        startup_layout.addWidget(self.startup_box)
        layout.addWidget(startup_group)
        layout.addStretch()

    # ------------------------------------------------------------------
    # Shared helpers

    def load_available_pets(self):
        self.pet_list.clear()
        gifs_folder = get_gifs_folder()
        os.makedirs(gifs_folder, exist_ok=True)
        filenames = sorted(
            [name for name in os.listdir(gifs_folder) if name.lower().endswith(".gif")]
        )
        self.day_pet_combo.clear()
        self.night_pet_combo.clear()
        for filename in filenames:
            path = os.path.join(gifs_folder, filename)
            item = QListWidgetItem(filename.replace(".gif", "").title())
            item.setData(Qt.UserRole, filename)
            movie = QMovie(path)
            movie.jumpToFrame(0)
            image = movie.currentImage()
            if not image.isNull():
                pixmap = QPixmap.fromImage(image).scaled(
                    48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation
                )
                item.setIcon(QIcon(pixmap))
            self.pet_list.addItem(item)
            self.day_pet_combo.addItem(filename)
            self.night_pet_combo.addItem(filename)

    def load_settings_to_ui(self):
        for i in range(self.pet_list.count()):
            item = self.pet_list.item(i)
            if item.data(Qt.UserRole) == self.settings.get("pet"):
                self.pet_list.setCurrentItem(item)
                break
        self.speed_slider.setValue(self.settings.get("animation_speed", 100))
        self.speed_label.setText(f"{self.speed_slider.value()}%")
        self.min_speed_spin.setValue(self.settings.get("min_speed", 80))
        self.max_speed_spin.setValue(self.settings.get("max_speed", 300))
        mode_map = {"mouse_speed": 0, "constant": 1, "always_on": 2}
        self.interaction_combo.setCurrentIndex(
            mode_map.get(self.settings.get("interaction_mode", "mouse_speed"), 0)
        )
        self.sensitivity_slider.setValue(self.settings.get("mouse_sensitivity", 3))
        self.sens_label.setText(str(self.settings.get("mouse_sensitivity", 3)))
        self.idle_spin.setValue(self.settings.get("idle_timeout", 10))
        self.multiplier_slider.setValue(self.settings.get("speed_multiplier", 12))
        self.mult_label.setText(str(self.settings.get("speed_multiplier", 12)))
        size = str(self.settings.get("icon_size", 64))
        idx = self.size_combo.findText(size)
        if idx >= 0:
            self.size_combo.setCurrentIndex(idx)

        self.companion_list.clear()
        for pet_name in self.settings.get("additional_pets", []):
            self.companion_list.addItem(pet_name)

        self.click_interaction_box.setChecked(self.settings.get("click_interactions", True))
        self.random_messages_box.setChecked(
            self.settings.get("random_messages_enabled", True)
        )
        self.random_min_spin.setValue(
            self.settings.get("random_message_interval_min", 5)
        )
        self.random_max_spin.setValue(
            self.settings.get("random_message_interval_max", 15)
        )
        day_idx = self.day_pet_combo.findText(self.settings.get("day_pet", "duck.gif"))
        if day_idx >= 0:
            self.day_pet_combo.setCurrentIndex(day_idx)
        night_idx = self.night_pet_combo.findText(
            self.settings.get("night_pet", "duck_sleep.gif")
        )
        if night_idx >= 0:
            self.night_pet_combo.setCurrentIndex(night_idx)
        self.day_night_box.setChecked(self.settings.get("day_night_mode_enabled", False))
        self.day_time_edit.setTime(QTime.fromString(self.settings.get("day_start", "07:00"), "HH:mm"))
        self.night_time_edit.setTime(
            QTime.fromString(self.settings.get("night_start", "21:00"), "HH:mm")
        )
        self.desktop_mode_box.setChecked(self.settings.get("desktop_pet_mode", False))
        self.desktop_size_spin.setValue(self.settings.get("desktop_pet_size", 160))
        self.desktop_speed_spin.setValue(self.settings.get("desktop_pet_speed", 6))

        self.breaks_box.setChecked(self.settings.get("scheduled_breaks_enabled", True))
        self.break_interval_spin.setValue(
            self.settings.get("scheduled_break_interval", 60)
        )
        self.activity_box.setChecked(self.settings.get("activity_tracker_enabled", True))
        self.activity_goal_spin.setValue(self.settings.get("activity_goal", 5000))
        self.mini_game_box.setChecked(self.settings.get("mini_games_enabled", True))

        theme = self.settings.get("theme", "auto")
        theme_index = self.theme_combo.findText(theme)
        if theme_index >= 0:
            self.theme_combo.setCurrentIndex(theme_index)
        self.startup_box.setChecked(self.settings.get("startup_enabled", False))

    def apply_theme(self, theme: str) -> None:
        palette = QPalette()
        if theme == "auto":
            self.setPalette(palette)
            return
        if theme == "dark":
            palette.setColor(QPalette.Window, QColor(35, 35, 40))
            palette.setColor(QPalette.WindowText, Qt.white)
            palette.setColor(QPalette.Base, QColor(25, 25, 30))
            palette.setColor(QPalette.Text, Qt.white)
            palette.setColor(QPalette.Button, QColor(50, 50, 60))
            palette.setColor(QPalette.ButtonText, Qt.white)
        else:
            palette = QApplication.palette()
        self.setPalette(palette)

    def on_pet_changed(self, current, _previous):
        if current:
            self.settings["pet"] = current.data(Qt.UserRole)

    def on_speed_changed(self, value: int):
        self.speed_label.setText(f"{value}%")
        self.settings["animation_speed"] = value

    def add_custom_pet(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Pet GIF", "", "GIF Files (*.gif)"
        )
        if not file_path:
            return
        gifs_folder = get_gifs_folder()
        os.makedirs(gifs_folder, exist_ok=True)
        filename = os.path.basename(file_path)
        dest_path = os.path.join(gifs_folder, filename)
        try:
            if os.path.abspath(file_path) != os.path.abspath(dest_path):
                from shutil import copy2

                copy2(file_path, dest_path)
            self.load_available_pets()
            for i in range(self.pet_list.count()):
                item = self.pet_list.item(i)
                if item.data(Qt.UserRole) == filename:
                    self.pet_list.setCurrentItem(item)
                    break
        except Exception as exc:
            QMessageBox.warning(self, "Error", f"Could not add pet: {exc}")

    def add_companion(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Companion GIF", "", "GIF Files (*.gif)"
        )
        if not file_path:
            return
        gifs_folder = get_gifs_folder()
        os.makedirs(gifs_folder, exist_ok=True)
        filename = os.path.basename(file_path)
        dest_path = os.path.join(gifs_folder, filename)
        try:
            if os.path.abspath(file_path) != os.path.abspath(dest_path):
                from shutil import copy2

                copy2(file_path, dest_path)
            pets = self.settings.setdefault("additional_pets", [])
            if filename not in pets:
                pets.append(filename)
                self.companion_list.addItem(filename)
                self.load_available_pets()
        except Exception as exc:
            QMessageBox.warning(self, "Error", f"Could not add companion: {exc}")

    def remove_companion(self):
        row = self.companion_list.currentRow()
        if row >= 0:
            item = self.companion_list.takeItem(row)
            current = item.text()
            pets = self.settings.get("additional_pets", [])
            if current in pets:
                pets.remove(current)

    def get_current_settings(self) -> dict:
        settings = self.settings.copy()
        settings.update(
            {
                "animation_speed": self.speed_slider.value(),
                "min_speed": self.min_speed_spin.value(),
                "max_speed": self.max_speed_spin.value(),
                "mouse_sensitivity": self.sensitivity_slider.value(),
                "idle_timeout": self.idle_spin.value(),
                "speed_multiplier": self.multiplier_slider.value(),
                "interaction_mode": ["mouse_speed", "constant", "always_on"][
                    self.interaction_combo.currentIndex()
                ],
                "icon_size": int(self.size_combo.currentText()),
                "click_interactions": self.click_interaction_box.isChecked(),
                "random_messages_enabled": self.random_messages_box.isChecked(),
                "random_message_interval_min": self.random_min_spin.value(),
                "random_message_interval_max": self.random_max_spin.value(),
                "day_night_mode_enabled": self.day_night_box.isChecked(),
                "day_pet": self.day_pet_combo.currentText(),
                "night_pet": self.night_pet_combo.currentText(),
                "day_start": self.day_time_edit.time().toString("HH:mm"),
                "night_start": self.night_time_edit.time().toString("HH:mm"),
                "desktop_pet_mode": self.desktop_mode_box.isChecked(),
                "desktop_pet_size": self.desktop_size_spin.value(),
                "desktop_pet_speed": self.desktop_speed_spin.value(),
                "scheduled_breaks_enabled": self.breaks_box.isChecked(),
                "scheduled_break_interval": self.break_interval_spin.value(),
                "activity_tracker_enabled": self.activity_box.isChecked(),
                "activity_goal": self.activity_goal_spin.value(),
                "mini_games_enabled": self.mini_game_box.isChecked(),
                "theme": self.theme_combo.currentText(),
                "startup_enabled": self.startup_box.isChecked(),
            }
        )
        companions = []
        for i in range(self.companion_list.count()):
            companions.append(self.companion_list.item(i).text())
        settings["additional_pets"] = companions
        return settings

    def apply_settings(self):
        self.settings = self.get_current_settings()
        self.apply_theme(self.settings.get("theme", "auto"))
        self.settings_changed.emit(self.settings)

    def save_and_close(self):
        self.apply_settings()
        save_settings(self.settings)
        self.close()

    def reset_to_defaults(self):
        self.settings = DEFAULT_SETTINGS.copy()
        self.load_available_pets()
        self.load_settings_to_ui()
        self.apply_settings()

    def closeEvent(self, event):
        self.hide()
        event.ignore()


class PetManager(QObject):
    """Coordinates tray icons, reminders, and interactive modes."""

    def __init__(self, app: QApplication):
        super().__init__()
        self.app = app
        self.settings = load_settings()
        self.activity_tracker = ActivityTracker(self.settings.get("activity_history", {}))
        self.pet_icons: List["PetTrayIcon"] = []
        self.desktop_pet: Optional[DesktopPetWindow] = None
        self.mini_game: Optional[MiniGameWindow] = None
        self.settings_window: Optional[SettingsWindow] = None

        self.random_message_timer = QTimer(self)
        self.random_message_timer.setSingleShot(True)
        self.random_message_timer.timeout.connect(self.show_random_message)

        self.break_timer = QTimer(self)
        self.break_timer.timeout.connect(self.show_break_reminder)

        self.day_night_timer = QTimer(self)
        self.day_night_timer.timeout.connect(self.refresh_day_night_mode)
        self.day_night_timer.start(5 * 60 * 1000)
        self.current_period = self.get_day_period()

    def start(self):
        self.ensure_pet_icons()
        self.configure_timers()
        if self.settings.get("desktop_pet_mode"):
            self.ensure_desktop_pet()
        if self.settings.get("startup_enabled"):
            update_startup_registration(True)

    def ensure_pet_icons(self):
        if not self.pet_icons:
            primary = PetTrayIcon(self, primary=True)
            primary.show()
            self.pet_icons.append(primary)
        desired = self.settings.get("additional_pets", [])
        for icon in list(self.pet_icons[1:]):
            if icon.pet_override not in desired:
                self.remove_companion(icon, save=False)
        current = [icon.pet_override for icon in self.pet_icons[1:]]
        for pet_name in desired:
            if pet_name not in current:
                self.add_companion(pet_name, save=False)
        self.refresh_day_night_mode(force=True)

    def get_primary_icon(self) -> Optional["PetTrayIcon"]:
        return self.pet_icons[0] if self.pet_icons else None

    def configure_timers(self):
        if self.settings.get("random_messages_enabled", True):
            self.schedule_random_message()
        else:
            self.random_message_timer.stop()
        if self.settings.get("scheduled_breaks_enabled", True):
            interval = max(10, self.settings.get("scheduled_break_interval", 60))
            self.break_timer.start(interval * 60 * 1000)
        else:
            self.break_timer.stop()

    def schedule_random_message(self):
        min_minutes = self.settings.get("random_message_interval_min", 5)
        max_minutes = self.settings.get("random_message_interval_max", 15)
        if max_minutes < min_minutes:
            max_minutes = min_minutes
        delay = random.randint(min_minutes, max_minutes)
        self.random_message_timer.start(delay * 60 * 1000)

    def show_random_message(self):
        if not self.settings.get("random_messages_enabled", True):
            return
        icon = self.get_primary_icon()
        if not icon:
            return
        steps = self.activity_tracker.today_total()
        message = random.choice(RANDOM_MESSAGES).format(steps=steps)
        icon.showMessage("Taskbar Pet", message, QSystemTrayIcon.Information, 8000)
        self.schedule_random_message()

    def show_break_reminder(self):
        if not self.settings.get("scheduled_breaks_enabled", True):
            return
        icon = self.get_primary_icon()
        if icon:
            icon.showMessage(
                "Time to breathe",
                "Stand up, roll your shoulders, maybe grab water!",
                QSystemTrayIcon.Information,
                10000,
            )

    def refresh_day_night_mode(self, force: bool = False):
        period = self.get_day_period()
        if not force and period == self.current_period:
            return
        self.current_period = period
        for icon in self.pet_icons:
            icon.reload_pet()
        if self.desktop_pet:
            self.desktop_pet.use_settings(self.settings)

    def get_day_period(self) -> str:
        if not self.settings.get("day_night_mode_enabled", False):
            return "day"
        now = datetime.datetime.now().time()
        day_start = datetime.datetime.strptime(
            self.settings.get("day_start", "07:00"), "%H:%M"
        ).time()
        night_start = datetime.datetime.strptime(
            self.settings.get("night_start", "21:00"), "%H:%M"
        ).time()
        if day_start < night_start:
            return "day" if day_start <= now < night_start else "night"
        return "night" if night_start <= now < day_start else "day"

    def resolve_pet_filename(self) -> str:
        if self.settings.get("day_night_mode_enabled", False):
            return (
                self.settings.get("day_pet")
                if self.current_period == "day"
                else self.settings.get("night_pet", self.settings.get("pet", "duck.gif"))
            )
        return self.settings.get("pet", "duck.gif")

    def record_activity(self, delta: int):
        if not self.settings.get("activity_tracker_enabled", True):
            return
        self.activity_tracker.add_movement(delta)

    def show_activity_report(self):
        total = self.activity_tracker.today_total()
        goal = self.settings.get("activity_goal", 5000)
        history = self.activity_tracker.streak()
        msg = (
            f"Today's movement: {total} units\n"
            f"Goal: {goal} units\n\n"
            f"Last {len(history)} days: {history}"
        )
        QMessageBox.information(None, "Activity Tracker", msg)

    def launch_mini_game(self):
        if not self.settings.get("mini_games_enabled", True):
            QMessageBox.information(None, "Mini Game", "Mini games are disabled in settings.")
            return
        if self.mini_game is None:
            self.mini_game = MiniGameWindow()
        self.mini_game.show()
        self.mini_game.raise_()
        self.mini_game.activateWindow()

    def ensure_desktop_pet(self):
        if not self.desktop_pet:
            self.desktop_pet = DesktopPetWindow()
        self.desktop_pet.use_settings(self.settings)

    def toggle_desktop_pet(self):
        enabled = not self.settings.get("desktop_pet_mode", False)
        self.settings["desktop_pet_mode"] = enabled
        if enabled:
            self.ensure_desktop_pet()
        elif self.desktop_pet:
            self.desktop_pet.hide()
        save_settings(self.serialize_settings())

    def add_companion(self, pet_name: str, save: bool = True):
        icon = PetTrayIcon(self, primary=False, pet_override=pet_name)
        icon.show()
        self.pet_icons.append(icon)
        if save:
            pets = self.settings.setdefault("additional_pets", [])
            if pet_name not in pets:
                pets.append(pet_name)
                save_settings(self.serialize_settings())

    def remove_companion(self, icon: "PetTrayIcon", save: bool = True):
        if icon in self.pet_icons and icon.primary:
            QMessageBox.warning(None, "Cannot remove", "Primary pet cannot be removed.")
            return
        if icon in self.pet_icons:
            self.pet_icons.remove(icon)
            icon.hide()
            icon.deleteLater()
        if save:
            pets = self.settings.get("additional_pets", [])
            if icon.pet_override in pets:
                pets.remove(icon.pet_override)
                save_settings(self.serialize_settings())

    def prompt_new_companion(self):
        gifs_folder = get_gifs_folder()
        file_path, _ = QFileDialog.getOpenFileName(
            None, "Select Companion", gifs_folder, "GIF Files (*.gif)"
        )
        if not file_path:
            return
        filename = os.path.basename(file_path)
        dest_path = os.path.join(gifs_folder, filename)
        try:
            if os.path.abspath(file_path) != os.path.abspath(dest_path):
                from shutil import copy2

                copy2(file_path, dest_path)
            self.add_companion(filename)
        except Exception as exc:
            QMessageBox.warning(None, "Error", f"Failed to add companion: {exc}")

    def handle_pet_click(self, icon: "PetTrayIcon"):
        if not self.settings.get("click_interactions", True):
            return
        icon.showMessage(
            "Hi friend!",
            random.choice([
                "Quack! Thanks for the boop!",
                "Opening mini game...",
                "Woo! That tickles.",
                "Need a break?",
            ]),
            QSystemTrayIcon.Information,
            4000,
        )
        if self.settings.get("mini_games_enabled", True):
            QTimer.singleShot(0, self.launch_mini_game)

    def show_settings_window(self):
        if self.settings_window is None:
            self.settings_window = SettingsWindow(self.serialize_settings())
            self.settings_window.settings_changed.connect(self.apply_new_settings)
        else:
            self.settings_window.settings = self.serialize_settings()
            self.settings_window.load_available_pets()
            self.settings_window.load_settings_to_ui()
            self.settings_window.apply_theme(self.settings.get("theme", "auto"))
        self.settings_window.show()
        self.settings_window.raise_()
        self.settings_window.activateWindow()

    def apply_new_settings(self, new_settings: dict):
        self.settings.update(new_settings)
        save_settings(self.serialize_settings())
        self.configure_timers()
        self.refresh_day_night_mode(force=True)
        for icon in self.pet_icons:
            icon.apply_icon_size()
        if self.settings.get("desktop_pet_mode"):
            self.ensure_desktop_pet()
        elif self.desktop_pet:
            self.desktop_pet.hide()
        update_startup_registration(self.settings.get("startup_enabled", False))
        self.ensure_pet_icons()

    def serialize_settings(self) -> dict:
        data = self.settings.copy()
        data["activity_history"] = self.activity_tracker.history
        return data


class PetTrayIcon(QSystemTrayIcon):
    """Animated system tray pet."""

    def __init__(self, manager: PetManager, primary: bool = False, pet_override: Optional[str] = None):
        super().__init__()
        self.manager = manager
        self.primary = primary
        self.pet_override = pet_override
        self.settings = manager.settings

        self.is_animating = False
        self.idle_count = 0
        self.prev_x, self.prev_y = get_cursor_pos()
        self.movie: Optional[QMovie] = None
        self.static_icon: Optional[QIcon] = None
        self.mouse_timer = QTimer(self)
        self.mouse_timer.timeout.connect(self.check_mouse)
        self.mouse_timer.start(30)

        self.activated.connect(self.on_tray_activated)
        self.setup_menu()
        self.reload_pet()

    def setup_menu(self):
        menu = QMenu()
        if self.primary:
            settings_action = menu.addAction("⚙️ Settings")
            settings_action.triggered.connect(self.manager.show_settings_window)
            mini_action = menu.addAction("🎮 Play Mini Game")
            mini_action.triggered.connect(self.manager.launch_mini_game)
            stats_action = menu.addAction("📊 Activity Report")
            stats_action.triggered.connect(self.manager.show_activity_report)
            desktop_action = menu.addAction("📍 Toggle Desktop Pet")
            desktop_action.triggered.connect(self.manager.toggle_desktop_pet)
            add_comp = menu.addAction("👥 Summon Companion")
            add_comp.triggered.connect(self.manager.prompt_new_companion)
        else:
            remove_action = menu.addAction("🗑️ Remove This Pet")
            remove_action.triggered.connect(lambda: self.manager.remove_companion(self))
        menu.addSeparator()
        quit_action = menu.addAction("❌ Exit")
        quit_action.triggered.connect(QApplication.quit)
        self.setContextMenu(menu)

    def reload_pet(self):
        pet_file = self.get_pet_filename()
        gif_path = os.path.join(get_gifs_folder(), pet_file)
        if not os.path.exists(gif_path):
            gif_path = os.path.join(get_gifs_folder(), "duck.gif")
            if not os.path.exists(gif_path):
                return
        if self.movie:
            self.movie.stop()
        self.movie = QMovie(gif_path)
        self.apply_icon_size()
        self.movie.jumpToFrame(0)
        self.static_icon = self.create_icon_from_frame()
        self.setIcon(self.static_icon)
        self.movie.frameChanged.connect(self.update_icon)
        name = pet_file.replace(".gif", "").title()
        self.setToolTip(f"Taskbar {name} 🐾")
        if self.settings.get("interaction_mode") == "always_on":
            self.movie.start()
            self.is_animating = True

    def apply_icon_size(self):
        if self.movie:
            size = self.settings.get("icon_size", 64)
            self.movie.setScaledSize(QSize(size, size))

    def get_pet_filename(self) -> str:
        if self.pet_override:
            return self.pet_override
        return self.manager.resolve_pet_filename()

    def create_icon_from_frame(self) -> QIcon:
        image = self.movie.currentImage()
        if image.isNull():
            size = self.settings.get("icon_size", 64)
            image = QImage(size, size, QImage.Format_ARGB32)
            image.fill(Qt.transparent)
        pixmap = QPixmap.fromImage(image)
        return QIcon(pixmap)

    def update_icon(self):
        if self.is_animating and self.movie:
            self.setIcon(self.create_icon_from_frame())

    def start_animation(self):
        if not self.is_animating and self.movie:
            self.movie.start()
            self.is_animating = True

    def stop_animation(self):
        if self.is_animating and self.movie:
            self.movie.stop()
            self.movie.jumpToFrame(0)
            if self.static_icon:
                self.setIcon(self.static_icon)
            self.is_animating = False

    def check_mouse(self):
        x, y = get_cursor_pos()
        delta = abs(x - self.prev_x) + abs(y - self.prev_y)
        mode = self.settings.get("interaction_mode", "mouse_speed")
        sensitivity = self.settings.get("mouse_sensitivity", 3)
        idle_timeout = self.settings.get("idle_timeout", 10)

        if mode == "always_on":
            if not self.is_animating:
                self.movie.setSpeed(self.settings.get("animation_speed", 100))
                self.start_animation()
        elif delta > sensitivity:
            self.idle_count = 0
            if mode == "mouse_speed":
                multiplier = self.settings.get("speed_multiplier", 12)
                min_speed = self.settings.get("min_speed", 80)
                max_speed = self.settings.get("max_speed", 320)
                base = self.settings.get("animation_speed", 100) / 100
                speed = int(max(min_speed, min(delta * multiplier * base, max_speed)))
                self.movie.setSpeed(speed)
            else:
                self.movie.setSpeed(self.settings.get("animation_speed", 100))
            self.start_animation()
        else:
            self.idle_count += 1
            if self.idle_count > idle_timeout:
                self.stop_animation()

        if delta:
            self.manager.record_activity(delta)
        self.prev_x, self.prev_y = x, y

    def on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.manager.handle_pet_click(self)
        elif reason == QSystemTrayIcon.DoubleClick:
            self.manager.launch_mini_game()


def load_settings() -> dict:
    settings_path = get_settings_path()
    if os.path.exists(settings_path):
        try:
            with open(settings_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            merged = DEFAULT_SETTINGS.copy()
            merged.update(data)
            return merged
        except Exception as exc:
            print(f"Could not load settings: {exc}")
    return DEFAULT_SETTINGS.copy()


def save_settings(settings: dict) -> None:
    settings_path = get_settings_path()
    try:
        with open(settings_path, "w", encoding="utf-8") as fh:
            json.dump(settings, fh, indent=2)
    except Exception as exc:
        print(f"Could not save settings: {exc}")


def update_startup_registration(enabled: bool) -> None:
    try:
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE)
    except FileNotFoundError:
        key = winreg.CreateKey(winreg.HKEY_CURRENT_USER, RUN_KEY)
    with key:
        if enabled:
            command = get_launch_command()
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, command)
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass


def get_launch_command() -> str:
    if getattr(sys, "frozen", False):
        return os.path.abspath(sys.executable)
    script = os.path.abspath(__file__)
    return f'"{sys.executable}" "{script}"'


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)

    if not QSystemTrayIcon.isSystemTrayAvailable():
        QMessageBox.critical(None, "Unavailable", "System tray not available on this system.")
        sys.exit(1)

    os.makedirs(get_gifs_folder(), exist_ok=True)

    manager = PetManager(app)
    manager.start()

    primary = manager.get_primary_icon()
    if primary:
        pet_name = primary.get_pet_filename().replace(".gif", "").title()
        print(f"🐾 {pet_name} is now in the system tray!")
        print("💡 Right-click the pet icon for more options.")

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

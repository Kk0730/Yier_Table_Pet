"""Small floating settings panel for reminder and display preferences."""
from PySide6.QtCore import Qt, QTime
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)


class SettingsWindow(QWidget):
    def __init__(self, pet_window):
        super().__init__()
        self.pet_window = pet_window
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.NoDropShadowWindowHint
        if self.pet_window.settings.get("always_on_top", True):
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowTitle("一二宝设置")
        self.setFixedSize(285, 390)
        self.setFont(pet_window.pick_font(10))
        self.build_ui()
        self.load_from_settings()

    def build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)
        panel = QFrame(self)
        panel.setObjectName("settingsPanel")
        panel.setStyleSheet(
            """
            QFrame#settingsPanel {
                background: #fffdf8;
                border: 3px solid #522b25;
                border-radius: 24px;
            }
            QLabel, QCheckBox { color: #522b25; background: transparent; }
            QSpinBox, QTimeEdit, QComboBox {
                background: #fff7e3;
                color: #522b25;
                border: 2px solid #522b25;
                border-radius: 13px;
                padding: 5px 7px;
            }
            QPushButton {
                background: #ffcfda;
                color: #522b25;
                border: 2px solid #522b25;
                border-radius: 14px;
                padding: 6px 10px;
            }
            QPushButton:hover { background: #ffb7bb; }
            QScrollArea { background: transparent; border: 0; }
            """
        )
        outer.addWidget(panel)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        title = QLabel("一二宝设置")
        title.setFont(self.pet_window.pick_font(12, bold=True))
        close_btn = QPushButton("×")
        close_btn.setFixedSize(30, 30)
        close_btn.clicked.connect(self.hide)
        header.addWidget(title)
        header.addStretch()
        header.addWidget(close_btn)
        layout.addLayout(header)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("settingsScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet(
            """
            QScrollArea#settingsScroll,
            QScrollArea#settingsScroll QWidget,
            QScrollArea#settingsScroll QViewport {
                background: #fffdf8;
                border: 0;
            }
            QScrollBar:vertical {
                background: transparent;
                width: 8px;
                margin: 2px;
            }
            QScrollBar::handle:vertical {
                background: #ffcfda;
                border: 1px solid #522b25;
                border-radius: 4px;
            }
            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {
                height: 0;
                background: transparent;
            }
            """
        )
        self.scroll.viewport().setAutoFillBackground(False)
        self.scroll.viewport().setStyleSheet("background: #fffdf8; border: 0;")
        content = QWidget()
        content.setObjectName("settingsContent")
        content.setAutoFillBackground(False)
        content.setStyleSheet("QWidget#settingsContent { background: #fffdf8; }")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(2, 2, 2, 2)
        content_layout.setSpacing(8)
        self.scroll.setWidget(content)

        self.always_on_top = QCheckBox("一二宝保持置顶")
        self.inactive_enabled = QCheckBox("久未学习时提醒")
        content_layout.addWidget(self.always_on_top)

        size_row = QHBoxLayout()
        size_row.addWidget(QLabel("桌宠大小"))
        self.size_combo = QComboBox()
        self.size_combo.addItem("小小只", "small")
        self.size_combo.addItem("标准", "standard")
        self.size_combo.addItem("大一点", "large")
        size_row.addWidget(self.size_combo)
        content_layout.addLayout(size_row)

        self.water_enabled = QCheckBox("喝水提醒")
        self.water_interval = self.minutes_spin(5, 180, 25)
        content_layout.addWidget(self.water_enabled)
        content_layout.addLayout(self.setting_row("喝水间隔", self.water_interval))

        self.break_enabled = QCheckBox("休息提醒")
        self.break_interval = self.minutes_spin(10, 240, 45)
        content_layout.addWidget(self.break_enabled)
        content_layout.addLayout(self.setting_row("休息间隔", self.break_interval))

        self.sleep_enabled = QCheckBox("睡觉时间提醒")
        self.sleep_time = QTimeEdit()
        self.sleep_time.setDisplayFormat("HH:mm")
        content_layout.addWidget(self.sleep_enabled)
        content_layout.addLayout(self.setting_row("睡觉时间", self.sleep_time))

        content_layout.addWidget(self.inactive_enabled)
        self.inactive_interval = self.minutes_spin(10, 240, 30)
        content_layout.addLayout(self.setting_row("久未学习", self.inactive_interval))
        content_layout.addStretch()

        layout.addWidget(self.scroll, 1)

        save_btn = QPushButton("保存设置")
        save_btn.clicked.connect(self.save_settings)
        layout.addWidget(save_btn)

    def minutes_spin(self, minimum, maximum, value):
        spin = QSpinBox()
        spin.setRange(minimum, maximum)
        spin.setSingleStep(5)
        spin.setValue(value)
        spin.setSuffix(" 分钟")
        return spin

    def setting_row(self, label_text, widget):
        row = QHBoxLayout()
        row.addWidget(QLabel(label_text))
        row.addWidget(widget)
        return row

    def load_from_settings(self):
        settings = self.pet_window.settings
        self.always_on_top.setChecked(settings["always_on_top"])
        self.water_enabled.setChecked(settings["water_enabled"])
        self.water_interval.setValue(settings["water_interval_minutes"])
        self.break_enabled.setChecked(settings["study_break_enabled"])
        self.break_interval.setValue(settings["study_break_interval_minutes"])
        self.sleep_enabled.setChecked(settings["sleep_enabled"])
        self.sleep_time.setTime(QTime.fromString(settings["sleep_time"], "HH:mm"))
        self.inactive_enabled.setChecked(settings["inactive_enabled"])
        self.inactive_interval.setValue(settings["inactive_interval_minutes"])
        idx = self.size_combo.findData(settings["pet_size"])
        self.size_combo.setCurrentIndex(max(0, idx))

    def save_settings(self):
        self.pet_window.settings.update(
            {
                "pet_size": self.size_combo.currentData(),
                "always_on_top": self.always_on_top.isChecked(),
                "water_enabled": self.water_enabled.isChecked(),
                "water_interval_minutes": self.water_interval.value(),
                "study_break_enabled": self.break_enabled.isChecked(),
                "study_break_interval_minutes": self.break_interval.value(),
                "sleep_enabled": self.sleep_enabled.isChecked(),
                "sleep_time": self.sleep_time.time().toString("HH:mm"),
                "inactive_enabled": self.inactive_enabled.isChecked(),
                "inactive_interval_minutes": self.inactive_interval.value(),
            }
        )
        self.pet_window.save_settings()
        self.pet_window.apply_settings()
        self.pet_window.say_text("设置保存好啦。", 2200)
        self.close()

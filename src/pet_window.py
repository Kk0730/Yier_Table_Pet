"""Main desktop pet window, state machine, menu, and reminder logic."""
import json
import math
import random
import time

from PySide6.QtCore import (
    QDate,
    QEasingCurve,
    QParallelAnimationGroup,
    QPoint,
    QPointF,
    QPropertyAnimation,
    QSize,
    Qt,
    QTimer,
    QTime,
)
from PySide6.QtGui import QCursor, QFont, QFontDatabase, QPainter, QPixmap
from PySide6.QtWidgets import QApplication, QGraphicsOpacityEffect, QLabel, QWidget

from .chat_panel import ChatPanel
from .constants import (
    ASSETS,
    CONFIG,
    DEFAULT_SETTINGS,
    MENU_ANGLES,
    MENU_RADIUS,
    PET_SIZE_PRESETS,
    SETTINGS_PATH,
    TASKS_PATH,
    WINDOW_SIZE_PRESETS,
)
from .settings_window import SettingsWindow
from .task_window import TaskWindow
from .widgets import BubbleLabel, IconButton
from .windows import remove_windows_frame


class YierPetWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.settings = self.load_settings()
        self.apply_window_chrome()
        self.setMouseTracking(True)
        self.pet_size = self.current_pet_size()
        self.resize(*self.current_window_size())
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.right() - self.width() - 30, screen.bottom() - self.height() - 10)

        self.lines = self.load_lines()
        self.pet_pixmaps = self.load_pet_pixmaps()
        self.current_state = "idle"
        self.base_state = "idle"
        self.study_started_at = None
        self.drag_offset = None
        self.menu_visible = False
        self.is_quitting = False
        self.task_window = None
        self.settings_window = None
        self.chat_panel = None

        self.pet_label = QLabel(self)
        self.pet_label.setFixedSize(self.pet_size, self.pet_size)
        self.pet_label.move(self.pet_position())
        self.pet_label.setPixmap(self.pet_pixmaps["idle"])
        self.pet_label.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.pet_effect = QGraphicsOpacityEffect(self.pet_label)
        self.pet_label.setGraphicsEffect(self.pet_effect)
        self.pet_effect.setOpacity(1)

        self.next_pet_label = QLabel(self)
        self.next_pet_label.setFixedSize(self.pet_size, self.pet_size)
        self.next_pet_label.move(self.pet_label.pos())
        self.next_pet_label.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.next_effect = QGraphicsOpacityEffect(self.next_pet_label)
        self.next_pet_label.setGraphicsEffect(self.next_effect)
        self.next_effect.setOpacity(0)
        self.next_pet_label.hide()

        self.bubble = BubbleLabel(self)
        self.bubble.setFont(self.pick_font(11))

        self.buttons = []
        self.create_menu()
        self.task_timer = QTimer(self)
        self.task_timer.timeout.connect(self.check_tasks)
        self.task_timer.start(30 * 1000)
        self.water_timer = QTimer(self)
        self.water_timer.setSingleShot(True)
        self.water_timer.timeout.connect(self.water_reminder)
        self.break_timer = QTimer(self)
        self.break_timer.setSingleShot(True)
        self.break_timer.timeout.connect(self.rest_reminder)
        self.inactive_timer = QTimer(self)
        self.inactive_timer.setSingleShot(True)
        self.inactive_timer.timeout.connect(self.inactive_nudge)
        self.sleep_timer = QTimer(self)
        self.sleep_timer.timeout.connect(self.check_sleep_reminder)
        self.sleep_timer.start(60 * 1000)
        self.sleep_reminded_date = None
        self.say("idle", 3200)
        self.restart_global_reminder_timers()
        self.schedule_idle_chatter()
        self.schedule_inactive_nudge()

    def pick_font(self, size, bold=False):
        families = set(QFontDatabase.families())
        family = "YouYuan" if "YouYuan" in families else "Microsoft YaHei UI"
        font = QFont(family, size)
        font.setBold(bold)
        return font

    def load_lines(self):
        with (CONFIG / "lines.json").open("r", encoding="utf-8-sig") as f:
            return json.load(f)

    def load_settings(self):
        if SETTINGS_PATH.exists():
            with SETTINGS_PATH.open("r", encoding="utf-8-sig") as f:
                loaded = json.load(f)
        else:
            loaded = {}
        settings = DEFAULT_SETTINGS.copy()
        settings.update(loaded)
        return settings

    def save_settings(self):
        SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
        with SETTINGS_PATH.open("w", encoding="utf-8") as f:
            json.dump(self.settings, f, ensure_ascii=False, indent=2)

    def apply_settings(self):
        self.apply_window_chrome()
        self.apply_pet_size()
        self.restart_global_reminder_timers()
        self.schedule_inactive_nudge()
        self.show()
        QTimer.singleShot(0, lambda: remove_windows_frame(self))

    def apply_window_chrome(self):
        flags = (
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.NoDropShadowWindowHint
        )
        if self.settings["always_on_top"]:
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_AlwaysStackOnTop, True)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        self.setAutoFillBackground(False)

    def current_pet_size(self):
        return PET_SIZE_PRESETS.get(self.settings.get("pet_size"), PET_SIZE_PRESETS["standard"])

    def current_window_size(self):
        return WINDOW_SIZE_PRESETS.get(self.settings.get("pet_size"), WINDOW_SIZE_PRESETS["standard"])

    def pet_position(self):
        return QPoint((self.width() - self.pet_size) // 2, self.height() - self.pet_size - 9)

    def menu_center_y(self):
        return self.pet_label.y() + 52

    def apply_pet_size(self):
        old_pos = self.pos()
        self.pet_size = self.current_pet_size()
        self.resize(*self.current_window_size())
        self.move(old_pos)
        self.pet_pixmaps = self.load_pet_pixmaps()
        self.pet_label.setFixedSize(self.pet_size, self.pet_size)
        self.next_pet_label.setFixedSize(self.pet_size, self.pet_size)
        self.pet_label.move(self.pet_position())
        self.next_pet_label.move(self.pet_label.pos())
        self.pet_label.setPixmap(self.pet_pixmaps.get(self.current_state, self.pet_pixmaps["idle"]))
        self.position_menu(1 if self.menu_visible else 0)

    def load_pet_pixmaps(self):
        pixmaps = {}
        for path in (ASSETS / "pet").glob("*.png"):
            pixmaps[path.stem] = QPixmap(str(path)).scaled(
                self.pet_size,
                self.pet_size,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        return pixmaps

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setCompositionMode(QPainter.CompositionMode.CompositionMode_Clear)
        painter.fillRect(self.rect(), Qt.GlobalColor.transparent)

    def create_menu(self):
        actions = [
            ("study", "开始/停止学习", self.toggle_study),
            ("timer", "今日任务", self.open_tasks),
            ("chat", "对话模式", self.open_chat),
            ("settings", "设置", self.open_settings),
            ("sleep", "退出", self.quit_app),
        ]
        for name, tooltip, command in actions:
            button = IconButton(ASSETS / "icons" / f"{name}.png", command, tooltip, self)
            self.buttons.append(button)
        self.position_menu(0)

    def enterEvent(self, _event):
        self.show_menu()

    def leaveEvent(self, _event):
        QTimer.singleShot(380, self.hide_menu_if_needed)

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.drag_offset = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self.drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.drag_offset)
            self.position_floating_panels()

    def moveEvent(self, event):
        super().moveEvent(event)
        self.position_floating_panels()

    def mouseReleaseEvent(self, _event):
        self.drag_offset = None

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.temporary_state("happy", "long_session_praise", 2600)

    def closeEvent(self, event):
        if not self.is_quitting:
            self.quit_app()
            event.ignore()
            return
        if self.chat_panel is not None:
            self.chat_panel.close()
        super().closeEvent(event)

    def show_menu(self):
        if self.menu_visible:
            return
        self.menu_visible = True
        for button in self.buttons:
            button.show()
        self.animate_menu(opening=True)

    def hide_menu_if_needed(self):
        if self.rect().contains(self.mapFromGlobal(QCursor.pos())):
            return
        self.hide_menu()

    def hide_menu(self):
        if not self.menu_visible:
            return
        self.animate_menu(opening=False)
        self.menu_visible = False

    def position_menu(self, t):
        center = QPointF(self.width() / 2, self.menu_center_y())
        radius = MENU_RADIUS * t
        for i, button in enumerate(self.buttons):
            angle = math.radians(MENU_ANGLES[i])
            x = center.x() + math.cos(angle) * radius - button.width() / 2
            y = center.y() + math.sin(angle) * radius - button.height() / 2
            button.move(round(x), round(y))

    def animate_menu(self, opening):
        group = QParallelAnimationGroup(self)
        for i, button in enumerate(self.buttons):
            start_pos = QPoint((self.width() - button.width()) // 2, self.menu_center_y() - 20)
            end_pos = self.menu_target_position(i)
            anim = QPropertyAnimation(button, b"pos", self)
            anim.setDuration(210)
            anim.setEasingCurve(QEasingCurve.Type.OutCubic)
            anim.setStartValue(start_pos if opening else button.pos())
            anim.setEndValue(end_pos if opening else start_pos)
            group.addAnimation(anim)

            fade = QPropertyAnimation(button.opacity, b"opacity", self)
            fade.setDuration(170)
            fade.setStartValue(0 if opening else 1)
            fade.setEndValue(1 if opening else 0)
            group.addAnimation(fade)
        if not opening:
            group.finished.connect(lambda: [b.hide() for b in self.buttons])
        group.start(QParallelAnimationGroup.DeletionPolicy.DeleteWhenStopped)

    def menu_target_position(self, i):
        center = QPointF(self.width() / 2, self.menu_center_y())
        angle = math.radians(MENU_ANGLES[i])
        return QPoint(
            round(center.x() + math.cos(angle) * MENU_RADIUS - 23),
            round(center.y() + math.sin(angle) * MENU_RADIUS - 23),
        )

    def set_state(self, state):
        if state not in self.pet_pixmaps or state == self.current_state:
            return
        self.current_state = state
        self.next_pet_label.setPixmap(self.pet_pixmaps[state])
        self.next_pet_label.show()

        fade_out = QPropertyAnimation(self.pet_effect, b"opacity", self)
        fade_out.setDuration(220)
        fade_out.setStartValue(1)
        fade_out.setEndValue(0)
        fade_out.setEasingCurve(QEasingCurve.Type.OutCubic)

        fade_in = QPropertyAnimation(self.next_effect, b"opacity", self)
        fade_in.setDuration(220)
        fade_in.setStartValue(0)
        fade_in.setEndValue(1)
        fade_in.setEasingCurve(QEasingCurve.Type.OutCubic)

        group = QParallelAnimationGroup(self)
        group.addAnimation(fade_out)
        group.addAnimation(fade_in)
        group.finished.connect(self.finish_state_swap)
        group.start(QParallelAnimationGroup.DeletionPolicy.DeleteWhenStopped)

    def finish_state_swap(self):
        self.pet_label.setPixmap(self.next_pet_label.pixmap())
        self.pet_effect.setOpacity(1)
        self.next_effect.setOpacity(0)
        self.next_pet_label.hide()

    def toggle_study(self):
        if self.study_started_at is None:
            self.study_started_at = time.time()
            self.base_state = "study"
            self.set_state("study")
            self.say("start_study", 3200)
        else:
            minutes = max(1, round((time.time() - self.study_started_at) / 60))
            self.study_started_at = None
            self.base_state = "idle"
            if minutes < 15:
                self.set_state("tease")
                self.say_text(f"学了 {minutes} 分钟。{self.pick_line('short_session_tease')}", 3800)
            elif minutes < 45:
                self.set_state("happy")
                self.say_text(f"学了 {minutes} 分钟。{self.pick_line('study_session_done')}", 3800)
            else:
                self.set_state("happy")
                self.say_text(f"学了 {minutes} 分钟。{self.pick_line('long_session_praise')}", 4200)
            QTimer.singleShot(3900, lambda: self.set_state("idle"))

    def open_tasks(self):
        if self.task_window is None:
            self.task_window = TaskWindow(self)
        self.position_side_panel(self.task_window)
        self.task_window.show()
        self.task_window.raise_()
        self.task_window.activateWindow()

    def open_settings(self):
        if self.settings_window is None:
            self.settings_window = SettingsWindow(self)
        else:
            self.settings_window.load_from_settings()
        self.position_side_panel(self.settings_window)
        self.settings_window.show()
        self.settings_window.raise_()
        self.settings_window.activateWindow()

    def open_chat(self):
        self.hide_menu()
        self.temporary_state("chat", "chat", 2600)
        if self.chat_panel is None:
            self.chat_panel = ChatPanel(self)
        self.position_side_panel(self.chat_panel)
        self.chat_panel.show()
        self.chat_panel.raise_()
        self.chat_panel.activateWindow()
        self.chat_panel.input.setFocus()
        if not self.chat_panel.messages:
            self.chat_panel.append_message("pet", "一二宝在这里呀，想和我说什么呢？")

    def quit_app(self):
        if self.is_quitting:
            return
        self.is_quitting = True
        for timer_name in ("task_timer", "water_timer", "break_timer", "inactive_timer", "sleep_timer"):
            timer = getattr(self, timer_name, None)
            if timer is not None:
                timer.stop()
        for window_name in ("task_window", "settings_window", "chat_panel"):
            window = getattr(self, window_name, None)
            if window is not None:
                window.close()
        app = QApplication.instance()
        if app is not None:
            app.quit()
        self.close()

    def position_side_panel(self, panel):
        screen = QApplication.primaryScreen().availableGeometry()
        target_x = self.x() - panel.width() - 8
        if target_x < screen.left() + 8:
            target_x = self.x() + self.width() + 8
        target_y = self.y() + max(0, self.height() - panel.height())
        target_y = max(screen.top() + 8, min(target_y, screen.bottom() - panel.height() - 8))
        panel.move(target_x, target_y)

    def position_floating_panels(self):
        for panel_name in ("task_window", "settings_window", "chat_panel"):
            panel = getattr(self, panel_name, None)
            if panel is not None and panel.isVisible():
                self.position_side_panel(panel)

    def check_tasks(self):
        if not TASKS_PATH.exists():
            return
        try:
            with TASKS_PATH.open("r", encoding="utf-8-sig") as f:
                data = json.load(f)
        except (OSError, json.JSONDecodeError):
            return
        today = QDate.currentDate().toString("yyyy-MM-dd")
        if data.get("date") != today:
            return
        now = QTime.currentTime()
        changed = False
        for task in data.get("tasks", []):
            if task.get("status") in ("done", "skipped"):
                continue
            start = QTime.fromString(task.get("start_time", ""), "HH:mm")
            if not start.isValid():
                continue
            seconds_to_start = now.secsTo(start)
            if -60 <= seconds_to_start <= 300 and not task.get("reminded_start"):
                self.temporary_state_text(
                    "notify",
                    f"{task['title']}：{self.pick_line('task_start_reminder')}",
                    3600
                )
                task["reminded_start"] = True
                changed = True
                break
            end = start.addSecs(int(task.get("duration_minutes", 0)) * 60)
            if now > end and not task.get("reminded_overdue"):
                self.temporary_state_text(
                    "tease",
                    f"{task['title']}：{self.pick_line('task_overdue_nudge')}",
                    3800
                )
                task["reminded_overdue"] = True
                changed = True
                break
        if changed:
            with TASKS_PATH.open("w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)

    def temporary_state(self, state, line_key, duration):
        previous = self.base_state
        self.set_state(state)
        self.say(line_key, duration)
        QTimer.singleShot(duration, lambda: self.set_state(previous))

    def temporary_state_text(self, state, text, duration):
        previous = self.base_state
        self.set_state(state)
        self.say_text(text, duration)
        QTimer.singleShot(duration, lambda: self.set_state(previous))

    def water_reminder(self):
        if not self.settings["water_enabled"]:
            return
        line_key = "water" if self.study_started_at is not None else "water_idle"
        self.temporary_state("water", line_key, 3600)
        self.water_timer.start(self.settings["water_interval_minutes"] * 60 * 1000)

    def rest_reminder(self):
        if not self.settings["study_break_enabled"]:
            return
        if self.study_started_at is None:
            self.temporary_state("sleepy", "break_idle", 4200)
        else:
            self.temporary_state("sleepy", "break", 4200)
        self.break_timer.start(self.settings["study_break_interval_minutes"] * 60 * 1000)

    def restart_global_reminder_timers(self):
        self.water_timer.stop()
        self.break_timer.stop()
        if self.settings["water_enabled"]:
            self.water_timer.start(self.settings["water_interval_minutes"] * 60 * 1000)
        if self.settings["study_break_enabled"]:
            self.break_timer.start(self.settings["study_break_interval_minutes"] * 60 * 1000)

    def check_sleep_reminder(self):
        if not self.settings["sleep_enabled"]:
            return
        today = QDate.currentDate().toString("yyyy-MM-dd")
        if self.sleep_reminded_date == today:
            return
        sleep_time = QTime.fromString(self.settings["sleep_time"], "HH:mm")
        if sleep_time.isValid() and QTime.currentTime() >= sleep_time:
            self.sleep_reminded_date = today
            self.temporary_state("sleepy", "break", 5200)
            self.say_text("到休息时间啦，今天也辛苦了。", 5200)

    def say(self, key, duration):
        self.say_text(self.pick_line(key), duration)

    def pick_line(self, key):
        return random.choice(self.lines.get(key, self.lines["idle"]))

    def say_text(self, text, duration):
        self.hide_menu()
        self.bubble.set_message(text)
        bubble_x = max(2, (self.width() - self.bubble.width()) // 2)
        self.bubble.move(bubble_x, 6)
        self.bubble.show()
        fade = QPropertyAnimation(self.bubble.opacity, b"opacity", self)
        fade.setDuration(180)
        fade.setStartValue(0)
        fade.setEndValue(1)
        fade.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)
        QTimer.singleShot(duration, self.hide_bubble)

    def hide_bubble(self):
        fade = QPropertyAnimation(self.bubble.opacity, b"opacity", self)
        fade.setDuration(220)
        fade.setStartValue(self.bubble.opacity.opacity())
        fade.setEndValue(0)
        fade.finished.connect(self.bubble.hide)
        fade.start(QPropertyAnimation.DeletionPolicy.DeleteWhenStopped)

    def schedule_idle_chatter(self):
        QTimer.singleShot(random.randint(45, 90) * 1000, self.idle_chatter)

    def idle_chatter(self):
        if self.study_started_at is None and self.base_state == "idle":
            self.say("idle", 3300)
        self.schedule_idle_chatter()

    def schedule_inactive_nudge(self):
        self.inactive_timer.stop()
        interval = self.settings["inactive_interval_minutes"] * 60 * 1000
        self.inactive_timer.start(interval)

    def inactive_nudge(self):
        if self.study_started_at is None and self.settings["inactive_enabled"]:
            self.temporary_state("sleepy", "inactive_nudge", 4200)
        self.schedule_inactive_nudge()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.quit_app()

    def sizeHint(self):
        width, height = self.current_window_size()
        return QSize(width, height)

"""Small floating task panel for daily study tasks."""
import json

from PySide6.QtCore import QDate, Qt, QTime
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTimeEdit,
    QVBoxLayout,
    QWidget,
)

from .constants import TASK_HISTORY_PATH, TASKS_PATH


class TaskWindow(QWidget):
    def __init__(self, pet_window):
        super().__init__()
        self.pet_window = pet_window
        self.tasks = self.load_tasks()
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.NoDropShadowWindowHint
        if self.pet_window.settings.get("always_on_top", True):
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setWindowTitle("一二宝今日任务")
        self.setFixedSize(285, 360)
        self.setFont(pet_window.pick_font(10))
        self.build_ui()
        self.refresh_tasks()

    def build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)

        panel = QFrame(self)
        panel.setObjectName("taskPanel")
        panel.setStyleSheet(
            """
            QFrame#taskPanel {
                background: #fffdf8;
                border: 3px solid #522b25;
                border-radius: 24px;
            }
            QLabel { color: #522b25; background: transparent; }
            QLineEdit, QTimeEdit, QSpinBox {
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
                padding: 5px 9px;
            }
            QPushButton:hover { background: #ffb7bb; }
            QCheckBox { color: #522b25; background: transparent; spacing: 8px; }
            QScrollArea { background: transparent; border: 0; }
            """
        )
        outer.addWidget(panel)

        layout = QVBoxLayout(panel)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        title = QLabel("今日任务")
        title.setFont(self.pet_window.pick_font(12, bold=True))
        close_btn = QPushButton("×")
        close_btn.setFixedSize(30, 30)
        close_btn.clicked.connect(self.hide)
        header.addWidget(title)
        header.addStretch()
        header.addWidget(close_btn)
        layout.addLayout(header)

        form = QFrame()
        form.setStyleSheet("QFrame { background: #fff7e3; border: 2px solid #522b25; border-radius: 18px; }")
        form_layout = QVBoxLayout(form)
        form_layout.setContentsMargins(10, 9, 10, 9)
        form_layout.setSpacing(6)

        self.title_input = QLineEdit()
        self.title_input.setPlaceholderText("任务名，比如 写作业")
        self.time_input = QTimeEdit()
        self.time_input.setDisplayFormat("HH:mm")
        self.time_input.setTime(QTime.currentTime())
        self.duration_input = QSpinBox()
        self.duration_input.setRange(5, 240)
        self.duration_input.setSingleStep(5)
        self.duration_input.setValue(45)
        self.duration_input.setSuffix(" 分钟")

        row = QHBoxLayout()
        row.addWidget(self.time_input)
        row.addWidget(self.duration_input)

        add_btn = QPushButton("添加任务")
        add_btn.clicked.connect(self.add_task)
        form_layout.addWidget(self.title_input)
        form_layout.addLayout(row)
        form_layout.addWidget(add_btn)
        layout.addWidget(form)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("taskScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setStyleSheet(
            """
            QScrollArea#taskScroll,
            QScrollArea#taskScroll QWidget,
            QScrollArea#taskScroll QViewport {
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
        self.task_holder = QWidget()
        self.task_holder.setObjectName("taskHolder")
        self.task_holder.setAutoFillBackground(False)
        self.task_holder.setStyleSheet("QWidget#taskHolder { background: #fffdf8; }")
        self.task_layout = QVBoxLayout(self.task_holder)
        self.task_layout.setContentsMargins(0, 0, 0, 0)
        self.task_layout.setSpacing(8)
        self.scroll.setWidget(self.task_holder)
        layout.addWidget(self.scroll, 1)

    def load_tasks(self):
        today = QDate.currentDate().toString("yyyy-MM-dd")
        if not TASKS_PATH.exists():
            return {"date": today, "tasks": []}
        with TASKS_PATH.open("r", encoding="utf-8-sig") as f:
            data = json.load(f)
        return self.migrate_tasks(data, today)

    def migrate_tasks(self, data, today):
        tasks = data.get("tasks", [])
        if data.get("date") == today:
            for task in tasks:
                task.setdefault("created_date", today)
            return {"date": today, "tasks": tasks}

        active_tasks = []
        history_items = []
        old_date = data.get("date", today)
        for task in tasks:
            task.setdefault("created_date", old_date)
            status = task.get("status", "pending")
            if status in ("done", "skipped"):
                task["archived_date"] = today
                history_items.append(task)
            else:
                task["status"] = "carried"
                task["carried_from"] = task.get("created_date", old_date)
                task["reminded_start"] = False
                task["reminded_overdue"] = False
                active_tasks.append(task)
        if history_items:
            self.append_history(old_date, history_items)
        migrated = {"date": today, "tasks": active_tasks}
        self.tasks = migrated
        self.save_tasks()
        return migrated

    def append_history(self, date_key, items):
        if TASK_HISTORY_PATH.exists():
            with TASK_HISTORY_PATH.open("r", encoding="utf-8-sig") as f:
                history = json.load(f)
        else:
            history = {}
        history.setdefault(date_key, [])
        history[date_key].extend(items)
        with TASK_HISTORY_PATH.open("w", encoding="utf-8") as f:
            json.dump(history, f, ensure_ascii=False, indent=2)

    def save_tasks(self):
        TASKS_PATH.parent.mkdir(parents=True, exist_ok=True)
        with TASKS_PATH.open("w", encoding="utf-8") as f:
            json.dump(self.tasks, f, ensure_ascii=False, indent=2)

    def add_task(self):
        title = self.title_input.text().strip()
        if not title:
            self.pet_window.say_text("任务名还空着哦。", 2200)
            return
        task = {
            "title": title,
            "start_time": self.time_input.time().toString("HH:mm"),
            "duration_minutes": self.duration_input.value(),
            "status": "pending",
            "created_date": self.tasks["date"],
            "reminded_start": False,
            "reminded_overdue": False,
        }
        self.tasks["tasks"].append(task)
        self.tasks["tasks"].sort(key=lambda item: item["start_time"])
        self.save_tasks()
        self.title_input.clear()
        self.pet_window.say_text("一二宝记好这个任务啦。", 2400)
        self.refresh_tasks()

    def refresh_tasks(self):
        while self.task_layout.count():
            item = self.task_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

        carried = [(i, t) for i, t in enumerate(self.tasks["tasks"]) if t.get("status") == "carried"]
        today_tasks = [(i, t) for i, t in enumerate(self.tasks["tasks"]) if t.get("status") != "carried"]

        if carried:
            self.task_layout.addWidget(self.section_label("待补任务"))
            for index, task in carried:
                self.task_layout.addWidget(self.make_task_row(index, task))

        self.task_layout.addWidget(self.section_label("今天计划"))
        if today_tasks:
            for index, task in today_tasks:
                self.task_layout.addWidget(self.make_task_row(index, task))
        else:
            empty = QLabel("今天还没有新任务。")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.task_layout.addWidget(empty)
        self.task_layout.addStretch()

    def section_label(self, text):
        label = QLabel(text)
        label.setFont(self.pet_window.pick_font(10, bold=True))
        label.setStyleSheet("padding: 6px 4px 0 4px;")
        return label

    def make_task_row(self, index, task):
        row = QFrame()
        row.setStyleSheet(
            "QFrame { background: #fff7e3; border: 2px solid #522b25; border-radius: 16px; }"
        )
        layout = QVBoxLayout(row)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(5)
        top = QHBoxLayout()
        checkbox = QCheckBox()
        checkbox.setChecked(task.get("status") == "done")
        checkbox.stateChanged.connect(lambda _state, i=index: self.toggle_done(i))
        title = QLabel(f"{task['start_time']}  {task['title']}")
        title.setWordWrap(True)
        title.setFont(self.pet_window.pick_font(10, bold=True))
        if task.get("status") == "carried":
            title.setText(f"待补  {task['title']}")
        duration = QLabel(f"{task['duration_minutes']}分钟")
        duration.setStyleSheet("background: #ffcfda; border: 1px solid #522b25; border-radius: 10px; padding: 3px 7px;")
        skip_btn = QPushButton("放弃")
        skip_btn.setToolTip("这个任务先不做了，放入历史")
        skip_btn.setStyleSheet(
            "background: #fffdf8; border: 1px solid #522b25; border-radius: 10px; padding: 3px 7px;"
        )
        skip_btn.clicked.connect(lambda _checked=False, i=index: self.skip_task(i))
        bottom = QHBoxLayout()
        top.addWidget(checkbox)
        top.addWidget(title, 1)
        bottom.addStretch()
        bottom.addWidget(duration)
        bottom.addWidget(skip_btn)
        layout.addLayout(top)
        layout.addLayout(bottom)
        return row

    def toggle_done(self, index):
        task = self.tasks["tasks"][index]
        task["status"] = "done" if task.get("status") != "done" else "pending"
        self.save_tasks()
        if task["status"] == "done":
            self.pet_window.temporary_state("happy", "task_done_praise", 2600)
        self.refresh_tasks()

    def skip_task(self, index):
        task = self.tasks["tasks"][index]
        task["status"] = "skipped"
        task["archived_date"] = self.tasks["date"]
        self.append_history(self.tasks["date"], [task])
        del self.tasks["tasks"][index]
        self.save_tasks()
        self.pet_window.say_text("好吧，这个先放弃吧。但别忘了完成哦！", 2400)
        self.refresh_tasks()

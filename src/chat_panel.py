"""Floating chat panel for local and AI-backed Yi-er conversations."""
import json
import random

from PySide6.QtCore import QRect, QThread, Qt, QTimer, QTime
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from .ai import AiReplyWorker
from .constants import CHAT_HISTORY_PATH


class ChatPanel(QWidget):
    def __init__(self, pet_window):
        super().__init__()
        self.pet_window = pet_window
        self.messages = self.load_history()
        self.ai_thread = None
        self.ai_worker = None
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool | Qt.WindowType.NoDropShadowWindowHint
        if self.pet_window.settings.get("always_on_top", True):
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(285, 248)
        self.setFont(self.pet_window.pick_font(10))
        self.build_ui()
        for message in self.messages[-30:]:
            self.add_message_widget(message["role"], message["text"], message["time"])

    def build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(6, 6, 6, 6)
        self.card = QFrame()
        self.card.setObjectName("chatCard")
        self.card.setStyleSheet(
            """
            QFrame#chatCard {
                background: #fffdf8;
                border: 3px solid #522b25;
                border-radius: 24px;
            }
            QScrollArea {
                background: transparent;
                border: 0;
            }
            QLineEdit {
                background: #fff7e3;
                border: 2px solid #522b25;
                border-radius: 15px;
                color: #522b25;
                padding: 6px 10px;
            }
            QPushButton {
                background: #ffb7bb;
                border: 2px solid #522b25;
                border-radius: 15px;
                color: #522b25;
                padding: 6px 10px;
            }
            QPushButton:hover {
                background: #ffc9cc;
            }
            """
        )
        outer.addWidget(self.card)

        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)

        header = QHBoxLayout()
        title = QLabel("和一二宝聊聊")
        title.setFont(self.pet_window.pick_font(12, bold=True))
        title.setStyleSheet("color: #522b25; border: 0; background: transparent;")
        close_btn = QPushButton("×")
        close_btn.setFixedSize(30, 30)
        close_btn.clicked.connect(self.hide)
        header.addWidget(title)
        header.addStretch()
        header.addWidget(close_btn)
        layout.addLayout(header)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("chatScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setStyleSheet(
            """
            QScrollArea#chatScroll,
            QScrollArea#chatScroll QWidget,
            QScrollArea#chatScroll QViewport {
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
        self.list_widget = QWidget()
        self.list_widget.setObjectName("chatList")
        self.list_widget.setAutoFillBackground(False)
        self.list_widget.setStyleSheet("QWidget#chatList { background: #fffdf8; }")
        self.message_layout = QVBoxLayout(self.list_widget)
        self.message_layout.setContentsMargins(2, 2, 2, 2)
        self.message_layout.setSpacing(8)
        self.message_layout.addStretch()
        self.scroll.setWidget(self.list_widget)
        self.scroll.verticalScrollBar().rangeChanged.connect(lambda _minimum, _maximum: self.scroll_to_bottom())
        layout.addWidget(self.scroll, 1)

        input_row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("说点什么...")
        self.input.returnPressed.connect(self.send_user_message)
        send_btn = QPushButton("发送")
        send_btn.clicked.connect(self.send_user_message)
        input_row.addWidget(self.input, 1)
        input_row.addWidget(send_btn)
        layout.addLayout(input_row)

    def load_history(self):
        if not CHAT_HISTORY_PATH.exists():
            return []
        try:
            with CHAT_HISTORY_PATH.open("r", encoding="utf-8-sig") as f:
                data = json.load(f)
            return data.get("messages", [])[-80:]
        except (OSError, json.JSONDecodeError):
            return []

    def save_history(self):
        CHAT_HISTORY_PATH.parent.mkdir(parents=True, exist_ok=True)
        with CHAT_HISTORY_PATH.open("w", encoding="utf-8") as f:
            json.dump({"messages": self.messages[-80:]}, f, ensure_ascii=False, indent=2)

    def current_time(self):
        return QTime.currentTime().toString("HH:mm")

    def send_user_message(self):
        text = self.input.text().strip()
        if not text:
            return
        self.input.clear()
        self.append_message("user", text)
        self.request_pet_reply(text)

    def append_message(self, role, text):
        message = {"role": role, "text": text, "time": self.current_time()}
        self.messages.append(message)
        self.messages = self.messages[-80:]
        self.add_message_widget(role, text, message["time"])
        self.save_history()

    def request_pet_reply(self, user_text):
        fallback = self.local_reply(user_text)
        self.input.setEnabled(False)
        if self.ai_thread is not None and self.ai_thread.isRunning():
            self.append_message("pet", fallback)
            self.input.setEnabled(True)
            return
        self.ai_thread = QThread(self)
        self.ai_worker = AiReplyWorker(self.messages[:], fallback)
        self.ai_worker.moveToThread(self.ai_thread)
        self.ai_thread.started.connect(self.ai_worker.run)
        self.ai_worker.finished.connect(self.finish_pet_reply)
        self.ai_worker.finished.connect(self.ai_thread.quit)
        self.ai_worker.finished.connect(self.ai_worker.deleteLater)
        self.ai_thread.finished.connect(self.ai_thread.deleteLater)
        self.ai_thread.start()

    def finish_pet_reply(self, reply):
        self.append_message("pet", reply)
        self.input.setEnabled(True)
        self.input.setFocus()
        self.ai_thread = None
        self.ai_worker = None

    def add_message_widget(self, role, text, shown_time):
        bubble = QLabel(f"{text}\n{shown_time}")
        bubble.setWordWrap(True)
        bubble.setFont(self.pet_window.pick_font(10, bold=True))
        bubble.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        bubble.setStyleSheet(
            """
            QLabel {
                background: %s;
                border: 2px solid #522b25;
                border-radius: 13px;
                color: #522b25;
                padding: 7px 9px;
            }
            """
            % ("#fff7e3" if role == "pet" else "#ffc9d2")
        )
        bubble.setMaximumWidth(190)
        bubble.setMinimumWidth(72)
        bubble.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.MinimumExpanding)
        width = min(190, max(72, bubble.fontMetrics().horizontalAdvance(text[:28]) + 28))
        text_rect = bubble.fontMetrics().boundingRect(
            QRect(0, 0, width - 18, 2000),
            Qt.TextFlag.TextWordWrap,
            f"{text}\n{shown_time}",
        )
        bubble.setFixedSize(width, text_rect.height() + 22)

        row = QHBoxLayout()
        row.setContentsMargins(0, 0, 0, 0)
        if role == "pet":
            row.addWidget(bubble)
            row.addStretch()
        else:
            row.addStretch()
            row.addWidget(bubble)

        insert_at = max(0, self.message_layout.count() - 1)
        self.message_layout.insertLayout(insert_at, row)
        self.list_widget.adjustSize()
        self.schedule_scroll_to_bottom()

    def schedule_scroll_to_bottom(self):
        for delay in (0, 35, 120):
            QTimer.singleShot(delay, self.scroll_to_bottom)

    def scroll_to_bottom(self):
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    def local_reply(self, text):
        lower = text.lower()
        keyword_replies = [
            (("累", "困", "疲惫", "不想"), ["辛苦啦，先慢慢呼一口气，一二宝陪你缓一下。", "累的话就把任务切小一点点，我们先赢一小格。"]),
            (("学习", "作业", "复习", "考试"), ["一二宝坐好监督你啦，先从最容易的一步开始。", "学习模式启动，小脑袋和你一起亮灯。"]),
            (("开心", "高兴", "棒", "完成"), ["哇，那一二宝也要跟着开心一下！", "很棒很棒，今天的小花给你贴上。"]),
            (("焦虑", "烦", "难受", "压力"), ["先别急，一二宝把桌角给你守住，我们一点点来。", "难受也可以说出来，不用马上变厉害。"]),
            (("喝水", "渴"), ["水杯举起来，一二宝检查一下。", "喝一口水，给自己补一点亮晶晶。"]),
            (("晚安", "睡觉"), ["晚安呀，今天已经很努力了。", "去睡吧，一二宝把明天的小勇气先放好。"]),
        ]
        for keywords, replies in keyword_replies:
            if any(keyword in lower or keyword in text for keyword in keywords):
                return random.choice(replies)
        return random.choice(
            [
                "一二宝听到啦，你继续说，我在这里。",
                "嗯嗯，这句话一二宝先轻轻接住。",
                "好呀，我们慢慢聊，不着急。",
                "一二宝点点头，感觉你还有好多想法。",
            ]
        )

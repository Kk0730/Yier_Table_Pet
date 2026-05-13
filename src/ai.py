"""AI reply worker for Gemini and OpenAI chat backends."""
import json
import os
import urllib.error
import urllib.request

from PySide6.QtCore import QObject, Signal

from .constants import (
    GEMINI_GENERATE_URL_TEMPLATE,
    GEMINI_KEY_PATH,
    OPENAI_KEY_PATH,
    OPENAI_RESPONSES_URL,
    YIER_SYSTEM_PROMPT,
)


class AiReplyWorker(QObject):
    finished = Signal(str)

    def __init__(self, messages, fallback_reply):
        super().__init__()
        self.messages = messages
        self.fallback_reply = fallback_reply

    def run(self):
        gemini_key = self.load_key(GEMINI_KEY_PATH, "GEMINI_API_KEY")
        openai_key = self.load_key(OPENAI_KEY_PATH, "OPENAI_API_KEY")
        if gemini_key:
            reply = self.request_gemini(gemini_key)
            self.finished.emit(reply or self.fallback_reply)
            return
        if not openai_key:
            self.finished.emit(self.fallback_reply)
            return

        reply = self.request_openai(openai_key)
        self.finished.emit(reply or self.fallback_reply)

    def request_openai(self, api_key):
        model = os.environ.get("YIER_OPENAI_MODEL", "gpt-4.1-mini").strip()
        input_messages = []
        for message in self.messages[-12:]:
            role = "assistant" if message.get("role") == "pet" else "user"
            input_messages.append({"role": role, "content": message.get("text", "")})

        payload = {
            "model": model,
            "instructions": YIER_SYSTEM_PROMPT,
            "input": input_messages,
            "max_output_tokens": 180,
        }
        request = urllib.request.Request(
            OPENAI_RESPONSES_URL,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                data = json.loads(response.read().decode("utf-8"))
            return self.extract_openai_reply(data).strip()
        except (OSError, urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError):
            return ""

    def request_gemini(self, api_key):
        model = os.environ.get("YIER_GEMINI_MODEL", "gemini-2.5-flash").strip()
        url = GEMINI_GENERATE_URL_TEMPLATE.format(model=model)
        contents = []
        for message in self.messages[-12:]:
            role = "model" if message.get("role") == "pet" else "user"
            contents.append({"role": role, "parts": [{"text": message.get("text", "")}]})
        payload = {
            "systemInstruction": {"parts": [{"text": YIER_SYSTEM_PROMPT}]},
            "contents": contents,
            "generationConfig": {
                "maxOutputTokens": 180,
                "temperature": 0.8,
            },
        }
        request = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "x-goog-api-key": api_key,
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                data = json.loads(response.read().decode("utf-8"))
            return self.extract_gemini_reply(data).strip()
        except (OSError, urllib.error.URLError, urllib.error.HTTPError, json.JSONDecodeError):
            return ""

    def load_key(self, path, env_name):
        api_key = os.environ.get(env_name, "").strip()
        if api_key:
            return api_key
        if path.exists():
            try:
                return path.read_text(encoding="utf-8").strip()
            except OSError:
                return ""
        return ""

    def extract_openai_reply(self, data):
        if data.get("output_text"):
            return data["output_text"]
        chunks = []
        for item in data.get("output", []):
            for content in item.get("content", []):
                if content.get("type") in ("output_text", "text"):
                    chunks.append(content.get("text", ""))
        return "".join(chunks)

    def extract_gemini_reply(self, data):
        chunks = []
        for candidate in data.get("candidates", []):
            for part in candidate.get("content", {}).get("parts", []):
                if part.get("text"):
                    chunks.append(part["text"])
        return "".join(chunks)

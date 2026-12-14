"""Jarvis-агент: голос -> локальный ИИ (Ollama, бесплатно) -> действия на компьютере.  Запуск: python agent.py
Нужны Ollama (ollama.com) и модель: ollama pull qwen3:4b"""
import ctypes
import os
import re
import subprocess
from pathlib import Path

import jarvis

MODEL = os.getenv("JARVIS_MODEL", "qwen3:4b")

FOLDER = Path.home() / "Documents" / "Jarvis"
SYSTEM = ("Ты Jarvis, голосовой помощник на Windows 11. Выполняй просьбы инструментами. "
          "Программы ставь через winget. Отвечай по-русски одной короткой фразой: "
          "она будет прочитана вслух. Не говори, что сделал, если инструмент вернул ошибку.")


def tool(name, description, *args):
    return {"type": "function", "function": {"name": name, "description": description, "parameters": {
        "type": "object", "properties": {a: {"type": "string"} for a in args},
        "required": list(args)}}}


TOOLS = [
    tool("play_music", "Включить трек или артиста в Яндекс Музыке (madk1d пиши латиницей)", "query"),
    tool("save_file", "Сохранить текстовый файл в Документы/Jarvis", "name", "text"),
    tool("powershell", "Выполнить команду PowerShell: открыть или установить программу и т.п. "
         "Пользователь подтверждает каждую команду.", "command"),
]


def confirm(command):
    # окно Да/Нет поверх всех окон; 6 = Да
    return ctypes.windll.user32.MessageBoxW(
        0, command, "Jarvis: выполнить команду?", 0x4 | 0x30 | 0x100 | 0x40000) == 6


def run_tool(name, args):
    if name == "play_music":
        query = args["query"]
        track = jarvis.find_track(query, query.lower() in jarvis.ALIASES.values())
        if not track or not track.albums:
            return "Трек не найден"
        jarvis.play(track)
        return f"Открыт трек: {track.title}"
    if name == "save_file":
        FOLDER.mkdir(parents=True, exist_ok=True)
        path = FOLDER / Path(args["name"]).name
        if path.exists():
            return "Такой файл уже есть, выбери другое имя"
        path.write_text(args["text"], encoding="utf-8")
        return f"Сохранено: {path}"
    if not confirm(args["command"]):
        return "Пользователь отказался"
    done = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + args["command"]],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=600)
    return f"код {done.returncode}\n{(done.stdout + done.stderr)[-3000:]}"


def ask(chat, request):
    messages = [{"role": "system", "content": SYSTEM}, {"role": "user", "content": request}]
    for _ in range(10):
        message = chat(model=MODEL, messages=messages, tools=TOOLS, think=False).message
        if not message.tool_calls:
            return message.content
        messages.append(message)
        for call in message.tool_calls:
            try:
                output = run_tool(call.function.name, call.function.arguments)
            except Exception as error:
                output = f"Ошибка: {error}"
            messages.append({"role": "tool", "tool_name": call.function.name, "content": output})
    return "Не получилось закончить задачу"


def handle(text):
    match = re.search(r"(?:джарвис|jarvis)\W+(.+)", text, re.I)
    if match:
        from ollama import chat
        jarvis.say(ask(chat, match.group(1)) or "Готово")


if __name__ == "__main__":
    jarvis.main(handle)

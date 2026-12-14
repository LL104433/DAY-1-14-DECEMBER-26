"""Jarvis: голосовой помощник для Яндекс Музыки (Windows 11).
Запуск:            python jarvis.py
Настроить кнопку:  python jarvis.py --calibrate
"""
import json
import logging
import os
import random
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
CLICK_FILE = HERE / "click.json"
# как слышит микрофон -> как артист пишется в Яндекс Музыке
ALIASES = {"мадкид": "madk1d", "мэдкид": "madk1d", "мад кид": "madk1d", "madkid": "madk1d"}
COMMAND = re.compile(
    r"(?:джарвис|jarvis)\W+(?:поставь|включи|сыграй)\s+(?:(?:песню|трек)\s+)?(.+)")


def parse(text):
    """'Джарвис, поставь песню мадкида' -> ('madk1d', True). Не команда -> None."""
    match = COMMAND.search(text.lower().replace("ё", "е"))
    if not match:
        return None
    query = match.group(1).strip(" .!?")
    for heard, real in ALIASES.items():
        if re.fullmatch(heard + r"[ауе]?", query):
            return real, True          # назван только артист
    return query, False


def say(text):
    import win32com.client
    win32com.client.Dispatch("SAPI.SpVoice").Speak(text)


def find_track(query, is_artist):
    from yandex_music import Client
    client = Client(os.getenv("YM_TOKEN")).init()
    if is_artist:
        found = client.search(query, type_="artist").artists
        if not found:
            return None
        tracks = found.results[0].get_tracks(page_size=10).tracks
        return random.choice(tracks) if tracks else None
    found = client.search(query, type_="track").tracks
    return found.results[0] if found else None


def play(track):
    os.startfile(f"yandexmusic://album/{track.albums[0].id}/track/{track.id}")
    if CLICK_FILE.exists():            # нажать Play, если сам не заиграл
        import pyautogui
        time.sleep(3)
        pyautogui.click(*json.loads(CLICK_FILE.read_text()))


def calibrate():
    import pyautogui
    print("Открой страницу трека и за 7 секунд наведи мышь на кнопку Play")
    time.sleep(7)
    CLICK_FILE.write_text(json.dumps(list(pyautogui.position())))
    print("Сохранено")


def handle(text):
    command = parse(text)
    if not command:
        return
    track = find_track(*command)
    if not track or not track.albums:
        say("Не нашёл такой трек")
        return
    say("Хорошо, открываю")
    play(track)


def main(handler=handle):
    import speech_recognition as sr
    logging.basicConfig(filename=HERE / "jarvis.log", level=logging.INFO, encoding="utf-8")
    recognizer = sr.Recognizer()
    with sr.Microphone() as mic:
        recognizer.adjust_for_ambient_noise(mic, duration=1)
        while True:
            try:
                audio = recognizer.listen(mic, phrase_time_limit=6)
                text = recognizer.recognize_google(audio, language="ru-RU")
                print("Услышал:", text)
                handler(text)
            except sr.UnknownValueError:
                pass                   # тишина или неразборчиво
            except Exception:
                logging.exception("Ошибка")
                time.sleep(2)


if __name__ == "__main__":
    calibrate() if "--calibrate" in sys.argv else main()

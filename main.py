import cv2
import numpy as np
import time
import os
import mss
import pydirectinput
import random
from pynput import keyboard

# ====================== НАСТРОЙКИ ======================
CAPTURE_REGION = (772, 361, 377, 117)   # x, y, ширина, высота
DIGITS_PATH = "digits"
THRESHOLD = 0.87

MODE = "delay"          # "delay" или "keyspoof"
DIGITS_COUNT = 5

DELAYS_MS = [0, 0, 0, 0, 0, 0]   # задержки между цифрами

MISTAKE_PERCENT = 3              # процент ошибок при вводе (хуманайзер)

HOTKEY_TOGGLE = keyboard.Key.f6  # запуск / пауза
HOTKEY_EXIT = keyboard.Key.f7    # выход
# ======================================================

pydirectinput.PAUSE = 0.000
pydirectinput.FAILSAFE = False

sct = mss.mss()

# Глобальные переменные
running = False
exit_requested = False


def load_templates():
    templates = {}
    for d in range(10):
        path = os.path.join(DIGITS_PATH, f"{d}.png")
        if os.path.exists(path):
            img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
            templates[str(d)] = img
    return templates


templates = load_templates()


def read_digits():
    x, y, w, h = CAPTURE_REGION
    monitor = {"top": y, "left": x, "width": w, "height": h}

    img = np.array(sct.grab(monitor))
    if img.shape[2] == 4:
        img = cv2.cvtColor(img, cv2.COLOR_BGRA2GRAY)
    else:
        img = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    detections = []
    for digit, tmpl in templates.items():
        if tmpl.shape[0] > img.shape[0] or tmpl.shape[1] > img.shape[1]:
            continue
        res = cv2.matchTemplate(img, tmpl, cv2.TM_CCOEFF_NORMED)
        yloc, xloc = np.where(res >= THRESHOLD)
        for pt_x, pt_y in zip(xloc, yloc):
            detections.append((pt_x, digit, tmpl.shape[1]))

    if not detections:
        return ""

    detections.sort(key=lambda x: x[0])

    final = []
    last_x = -1000
    for x, digit, tw in detections:
        if x - last_x > tw * 0.55:
            final.append(digit)
            last_x = x

    return "".join(final)


ADJACENT_DIGITS = {
    '1': ['2'], 
    '2': ['1','3'], 
    '3': ['2','4'], 
    '4': ['3','5'],
    '5': ['4','6'], 
    '6': ['5','7'], 
    '7': ['6','8'], 
    '8': ['7','9'],
    '9': ['8','0'], 
    '0': ['9']
}


def maybe_wrong_digit(correct):
    if random.random() * 100 >= MISTAKE_PERCENT:
        return correct
    neighbors = ADJACENT_DIGITS.get(correct, [])
    if neighbors:
        return random.choice(neighbors)
    return random.choice([d for d in "0123456789" if d != correct])


# ====================== DELAY MODE ======================
def delay_mode():
    global running, exit_requested
    last_digits = ""

    print("Delay mode запущен. F6 — пауза/старт, F7 — выход")

    while not exit_requested:
        if not running:
            time.sleep(0.1)
            continue

        digits = read_digits()[:DIGITS_COUNT]

        if digits and digits != last_digits:
            print(f"Обнаружена капча: {digits}")
            for i, char in enumerate(digits):
                base = DELAYS_MS[i] if i < len(DELAYS_MS) else 0
                delay = base + random.randint(-20, 20) if i > 0 else random.randint(0, 100)
                time.sleep(max(0, delay) / 1000.0)
                pydirectinput.write(maybe_wrong_digit(char))

            # Enter
            enter_delay = DELAYS_MS[-1] + random.randint(-20, 20) if DELAYS_MS else 40
            time.sleep(max(0, enter_delay) / 1000.0)
            pydirectinput.press("enter")

            last_digits = digits

        time.sleep(0.0015)


# ====================== START ======================
def on_key_press(key):
    global running, exit_requested
    try:
        if key == HOTKEY_TOGGLE:
            running = not running
            print(f"Скрипт {'ЗАПУЩЕН' if running else 'НА ПАУЗЕ'}")
            return False
        if key == HOTKEY_EXIT:
            exit_requested = True
            print("Выход из скрипта...")
            return False
    except:
        pass


if __name__ == "__main__":
    print("xsoft ahk запущен")
    print(f"Режим: {MODE} | F6 — toggle | F7 — выход")
    time.sleep(2)

    listener = keyboard.Listener(on_press=on_key_press)
    listener.start()

    try:
        if MODE == "delay":
            delay_mode()
        else:
            print("Keyspoof mode пока не активирован в этой версии")
    except KeyboardInterrupt:
        print("Скрипт остановлен пользователем")
    finally:
        listener.stop()
"""
Jarvis Three Modes v3
Mode 1 = Computer Act (local PC commands + power events)
Mode 2 = AI Model (DeepSeek via OpenRouter)
Mode 3 = Math Local (solve math locally)

Voice-to-text added:
- Speak into your microphone
- Jarvis converts speech to text
- You can still type if the mic is not available
"""

import ast
import datetime as dt
import os
import subprocess
import webbrowser
from pathlib import Path

import requests
from dotenv import load_dotenv

try:
    import pyttsx3
except Exception:
    pyttsx3 = None

try:
    import pyautogui
except Exception:
    pyautogui = None

try:
    import speech_recognition as sr
except Exception:
    sr = None


BASE_DIR = Path(__file__).resolve().parent

for env_name in (".env", "api.env"):
    env_file = BASE_DIR / env_name
    if env_file.exists():
        load_dotenv(env_file)

API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()
MODEL = os.getenv("OPENROUTER_MODEL", "deepseek/deepseek-r1")
REFERER = os.getenv("OPENROUTER_REFERER", "http://localhost")
APP_TITLE = os.getenv("OPENROUTER_TITLE", "Jarvis Three Modes")

tts = None
if pyttsx3 is not None:
    try:
        tts = pyttsx3.init()
        tts.setProperty("rate", 185)
    except Exception:
        tts = None


MODE_NAMES = {
    1: "Computer Act",
    2: "AI Model",
    3: "Math Local",
}

PENDING_POWER_ACTION = None  # shutdown / restart / logout
INPUT_MODE = "voice"         # voice / text


def speak(text: str) -> None:
    print(f"Jarvis: {text}")
    if tts is not None and text.strip():
        try:
            tts.say(text)
            tts.runAndWait()
        except Exception:
            pass


def listen_voice() -> str | None:
    """
    Uses your microphone and converts speech to text.
    Returns None if voice recognition is unavailable or fails.
    """
    if sr is None:
        return None

    try:
        recognizer = sr.Recognizer()
        with sr.Microphone() as source:
            print("Listening...")
            recognizer.adjust_for_ambient_noise(source, duration=0.4)
            audio = recognizer.listen(source, timeout=6, phrase_time_limit=8)

        try:
            text = recognizer.recognize_google(audio)
            print(f"You: {text}")
            return text.strip()
        except sr.UnknownValueError:
            speak("Sorry, I could not understand that.")
            return None
        except sr.RequestError as e:
            speak(f"Speech service error: {e}")
            return None
    except Exception as e:
        speak(f"Voice input not available: {e}")
        return None


def get_user_input() -> str:
    """
    Voice-first input with text fallback.
    Type 'text' to switch to typing, or 'voice' to speak.
    """
    global INPUT_MODE

    if INPUT_MODE == "voice":
        voice = listen_voice()
        if voice:
            return voice
        # fallback to typing if voice fails
        return input("You (text fallback): ").strip()

    typed = input("You: ").strip()
    if typed.lower() == "voice":
        INPUT_MODE = "voice"
        speak("Voice input enabled.")
        return ""
    return typed


def safe_math(expr: str):
    expr = expr.strip()
    if not expr:
        return None

    allowed = (
        ast.Expression, ast.BinOp, ast.UnaryOp, ast.Constant,
        ast.Add, ast.Sub, ast.Mult, ast.Div, ast.FloorDiv, ast.Mod,
        ast.Pow, ast.USub, ast.UAdd, ast.Load
    )

    try:
        tree = ast.parse(expr, mode="eval")
        for node in ast.walk(tree):
            if not isinstance(node, allowed):
                return None
        return eval(compile(tree, "<math>", "eval"), {"__builtins__": {}})
    except Exception:
        return None


def open_app(text: str) -> str | None:
    t = text.lower()
    try:
        if "notepad" in t:
            subprocess.Popen("notepad")
            return "Opening Notepad."
        if "calculator" in t or "calc" in t:
            subprocess.Popen("calc")
            return "Opening Calculator."
        if "paint" in t:
            subprocess.Popen("mspaint")
            return "Opening Paint."
        if "explorer" in t or "file explorer" in t or "files" in t:
            subprocess.Popen("explorer")
            return "Opening File Explorer."
        if "chrome" in t:
            webbrowser.open("https://google.com")
            return "Opening your browser."
        if "youtube" in t:
            webbrowser.open("https://youtube.com")
            return "Opening YouTube."
        if "google" in t:
            webbrowser.open("https://google.com")
            return "Opening Google."
    except Exception as e:
        return f"Error opening app: {e}"
    return None


def take_screenshot() -> str:
    if pyautogui is None:
        return "Screenshot is unavailable because pyautogui is not installed."
    try:
        name = f"screenshot_{dt.datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        pyautogui.screenshot(name)
        return f"Saved screenshot as {name}"
    except Exception as e:
        return f"Error taking screenshot: {e}"


def start_power_action(action: str) -> str:
    global PENDING_POWER_ACTION
    PENDING_POWER_ACTION = action
    return (
        f"This will {action} the computer. "
        f"Type: confirm {action} to continue, or type cancel to stop."
    )


def run_power_action(action: str) -> str:
    try:
        if action == "shutdown":
            subprocess.Popen("shutdown /s /t 0", shell=True)
            return "Shutting down now."
        if action == "restart":
            subprocess.Popen("shutdown /r /t 0", shell=True)
            return "Restarting now."
        if action == "logout":
            subprocess.Popen("shutdown /l", shell=True)
            return "Logging out now."
        return "Unknown power action."
    except Exception as e:
        return f"Error running power action: {e}"


def is_quick_local_command(text: str):
    global PENDING_POWER_ACTION, INPUT_MODE
    t = text.lower().strip()

    if not t:
        return "Please say or type something."

    if t == "voice mode":
        INPUT_MODE = "voice"
        return "Voice input enabled."

    if t == "text mode":
        INPUT_MODE = "text"
        return "Text input enabled."

    if PENDING_POWER_ACTION:
        if t == "cancel":
            PENDING_POWER_ACTION = None
            return "Cancelled."
        if t == f"confirm {PENDING_POWER_ACTION}":
            action = PENDING_POWER_ACTION
            PENDING_POWER_ACTION = None
            return run_power_action(action)
        return (
            f"Pending action: {PENDING_POWER_ACTION}. "
            f"Type confirm {PENDING_POWER_ACTION} or cancel."
        )

    if t in {"exit", "quit", "bye", "goodbye"}:
        return "__exit__"

    if t in {"help", "menu", "commands"}:
        return (
            "Commands: time, date, open notepad, open calculator, open paint, "
            "open explorer, open youtube, screenshot, shutdown, restart, logout, "
            "voice mode, text mode, mode 1, mode 2, mode 3"
        )

    if t in {"time", "what time is it", "tell me the time"} or t.endswith(" time"):
        return dt.datetime.now().strftime("%I:%M %p")

    if t in {"date", "what is the date", "tell me the date"} or t.endswith(" date"):
        return dt.datetime.now().strftime("%A, %d %B %Y")

    if "shutdown" in t:
        return start_power_action("shutdown")
    if "restart" in t or "reboot" in t:
        return start_power_action("restart")
    if "log out" in t or "logout" in t or "sign out" in t or "logoff" in t:
        return start_power_action("logout")

    app_result = open_app(t)
    if app_result:
        return app_result

    if "screenshot" in t:
        return take_screenshot()

    math_text = t.replace("what is", "").replace("calculate", "").replace("solve", "").strip()
    math_text = math_text.rstrip("?").strip()
    result = safe_math(math_text)
    if result is not None:
        return str(result)

    return None


def ask_ai_stream(prompt: str) -> str:
    if not API_KEY:
        return "No OpenRouter API key found. Add OPENROUTER_API_KEY to .env or api.env"

    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": REFERER,
        "X-Title": APP_TITLE,
    }

    payload = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are Jarvis, a helpful desktop assistant. "
                    "Keep answers clear and not too long unless the user asks for detail."
                ),
            },
            {"role": "user", "content": prompt},
        ],
        "temperature": 0.4,
        "max_tokens": 250,
        "stream": True,
    }

    answer_parts = []

    try:
        with requests.post(url, headers=headers, json=payload, stream=True, timeout=90) as r:
            if r.status_code != 200:
                return f"Error: OpenRouter returned {r.status_code} - {r.text}"

            print("Jarvis: ", end="", flush=True)
            for raw_line in r.iter_lines(decode_unicode=True):
                if not raw_line or not raw_line.startswith("data: "):
                    continue

                data = raw_line[6:].strip()
                if data == "[DONE]":
                    break

                try:
                    event = __import__("json").loads(data)
                    delta = event["choices"][0].get("delta", {}).get("content", "")
                    if delta:
                        answer_parts.append(delta)
                        print(delta, end="", flush=True)
                except Exception:
                    pass

            print()
            return "".join(answer_parts).strip() or "No response received."
    except Exception as e:
        return f"Error contacting AI: {e}"


def handle_mode_1(cmd: str) -> str:
    local = is_quick_local_command(cmd)
    if local is not None:
        return local
    return (
        "Mode 1 is Computer Act. Try local commands like open notepad, "
        "time, date, screenshot, shutdown, restart, logout, voice mode, or text mode."
    )


def handle_mode_2(cmd: str) -> str:
    local = is_quick_local_command(cmd)
    if local is not None:
        return local
    return ask_ai_stream(cmd)


def handle_mode_3(cmd: str) -> str:
    t = cmd.lower().strip()

    if t in {"exit", "quit", "bye", "goodbye"}:
        return "__exit__"

    if t in {"help", "menu", "commands"}:
        return "Ask math like 2+2, 10*(3+1), 7/2, or switch to mode 1 or mode 2."

    if "mode 1" in t:
        return "__mode_1__"
    if "mode 2" in t:
        return "__mode_2__"

    math_text = t.replace("what is", "").replace("calculate", "").replace("solve", "").strip()
    math_text = math_text.rstrip("?").strip()
    result = safe_math(math_text)

    if result is not None:
        return str(result)

    return "Mode 3 is Math Local. Please ask a math question or switch to mode 2 for AI."


def choose_mode() -> int:
    speak("Choose a mode: 1 for Computer Act, 2 for AI Model, 3 for Math Local.")
    while True:
        choice = input("Select mode (1/2/3): ").strip()
        if choice in {"1", "2", "3"}:
            return int(choice)
        print("Please enter 1, 2, or 3.")


def choose_input_mode():
    global INPUT_MODE
    speak("Choose input mode: voice or text.")
    while True:
        choice = input("Input mode (voice/text): ").strip().lower()
        if choice in {"voice", "text"}:
            INPUT_MODE = choice
            return
        print("Please enter voice or text.")


def main():
    mode = choose_mode()
    choose_input_mode()
    speak(f"Mode {mode} selected: {MODE_NAMES[mode]}")
    speak(f"Input mode selected: {INPUT_MODE}")

    if not API_KEY:
        speak("Warning: OpenRouter API key not found. AI mode will not work until you add it.")

    while True:
        try:
            if INPUT_MODE == "voice":
                cmd = get_user_input()
                if not cmd:
                    continue
            else:
                cmd = input(f"[Mode {mode}] You: ").strip()

            if cmd.lower() in {"mode 1", "switch to mode 1"}:
                mode = 1
                speak("Switched to Computer Act mode.")
                continue
            if cmd.lower() in {"mode 2", "switch to mode 2"}:
                mode = 2
                speak("Switched to AI Model mode.")
                continue
            if cmd.lower() in {"mode 3", "switch to mode 3"}:
                mode = 3
                speak("Switched to Math Local mode.")
                continue

            if mode == 1:
                result = handle_mode_1(cmd)
            elif mode == 2:
                result = handle_mode_2(cmd)
            else:
                result = handle_mode_3(cmd)

            if result == "__exit__":
                speak("Goodbye!")
                break
            if result == "__mode_1__":
                mode = 1
                speak("Switched to Computer Act mode.")
                continue
            if result == "__mode_2__":
                mode = 2
                speak("Switched to AI Model mode.")
                continue

            speak(result)

        except KeyboardInterrupt:
            speak("Goodbye!")
            break
        except Exception as e:
            speak(f"Error: {e}")


if __name__ == "__main__":
    main()

from pystray import MenuItem as item
from pathlib import Path
import queue
import subprocess
import threading
import tkinter as tk
import pystray
import PIL.Image


BASE_DIR = Path(__file__).resolve().parent
TARGET_APPS_FILE = BASE_DIR / "target_apps.txt"
ECO_PLAN = "a1841308-3541-4fab-bc81-f71556f20b4a"
PERFORMANCE_PLAN = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"

imageG = PIL.Image.open("green.png")
imageR = PIL.Image.open("red.png")
eco_mode = None
check_target_apps = True
stop_event = threading.Event()
editor_queue = queue.Queue()
target_exes_lock = threading.Lock()


def trim_after_exe(line):
    exe_index = line.casefold().find(".exe")

    if exe_index == -1:
        return line.strip()

    return line[:exe_index + len(".exe")].strip()


def parse_target_exes(text):
    return {
        trim_after_exe(line)
        for line in text.splitlines()
        if trim_after_exe(line)
    }


def sanitize_target_apps_text(text):
    return "\n".join(trim_after_exe(line) for line in text.split("\n"))


def load_target_exes():
    if not TARGET_APPS_FILE.exists():
        return set()

    return parse_target_exes(TARGET_APPS_FILE.read_text())


target_exes = load_target_exes()


def set_eco_mode():
    global eco_mode

    if eco_mode is True:
        return

    icon.icon = imageG
    subprocess.run(["powercfg", "/s", ECO_PLAN])
    eco_mode = True


def set_performance_mode():
    global eco_mode

    if eco_mode is False:
        return

    icon.icon = imageR
    subprocess.run(["powercfg", "/s", PERFORMANCE_PLAN])
    eco_mode = False


def target_exe_is_running():
    with target_exes_lock:
        current_target_exes = target_exes.copy()

    if not current_target_exes:
        return False

    result = subprocess.run(["tasklist"], capture_output=True, text=True)
    tasklist_output = result.stdout.casefold()

    return any(exe.casefold() in tasklist_output for exe in current_target_exes)


def monitor_apps():
    while not stop_event.is_set():
        if not check_target_apps:
            stop_event.wait(1)
            continue

        if target_exe_is_running():
            set_performance_mode()
        else:
            set_eco_mode()

        stop_event.wait(1)


def action():
    if eco_mode:
        set_performance_mode()
    else:
        set_eco_mode()


def open_target_apps_editor():
    editor_queue.put("open")


def toggle_check_target_apps():
    global check_target_apps

    check_target_apps = not check_target_apps
    icon.update_menu()


def run_editor_ui():
    root = tk.Tk()
    root.withdraw()
    editor_window = None

    def show_editor():
        nonlocal editor_window

        if editor_window and editor_window.winfo_exists():
            editor_window.lift()
            editor_window.focus_force()
            return

        is_sanitizing = False

        def sanitize_editor_text(event=None):
            nonlocal is_sanitizing

            if is_sanitizing:
                return

            current_text = text.get("1.0", "end-1c")
            sanitized_text = sanitize_target_apps_text(current_text)

            if current_text == sanitized_text:
                return

            is_sanitizing = True
            text.delete("1.0", tk.END)
            text.insert("1.0", sanitized_text)
            text.mark_set(tk.INSERT, "end-1c")
            is_sanitizing = False

        def save_target_apps():
            global target_exes

            sanitized_text = sanitize_target_apps_text(text.get("1.0", "end-1c"))
            new_target_exes = parse_target_exes(sanitized_text)

            with target_exes_lock:
                target_exes = new_target_exes

            TARGET_APPS_FILE.write_text("\n".join(sorted(new_target_exes)))
            editor_window.destroy()

        with target_exes_lock:
            current_target_exes = sorted(target_exes)

        editor_window = tk.Toplevel(root)
        editor_window.title("Change Target Apps")
        editor_window.resizable(False, False)

        text = tk.Text(editor_window, width=40, height=12)
        text.pack(padx=10, pady=(10, 6))
        text.insert("1.0", "\n".join(current_target_exes))
        text.bind("<KeyRelease>", sanitize_editor_text)
        text.bind("<<Paste>>", lambda event: editor_window.after_idle(sanitize_editor_text))

        button_frame = tk.Frame(editor_window)
        button_frame.pack(padx=10, pady=(0, 10), fill=tk.X)

        save_button = tk.Button(button_frame, text="Save", command=save_target_apps)
        save_button.pack(side=tk.RIGHT)

        cancel_button = tk.Button(button_frame, text="Cancel", command=editor_window.destroy)
        cancel_button.pack(side=tk.RIGHT, padx=(0, 6))

        editor_window.lift()
        editor_window.attributes("-topmost", True)
        editor_window.after(250, lambda: editor_window.attributes("-topmost", False))
        text.focus_force()

    def poll_editor_queue():
        try:
            while True:
                command = editor_queue.get_nowait()

                if command == "open":
                    show_editor()
                elif command == "stop":
                    root.destroy()
                    return
        except queue.Empty:
            pass

        root.after(10, poll_editor_queue)

    root.after(10, poll_editor_queue)
    root.mainloop()


def action2():
    editor_queue.put("stop")
    stop_event.set()
    icon.stop()


menu = (
    item('ChangeMode', action,default=True,visible=False),
    item('Check For Target Apps', toggle_check_target_apps, checked=lambda _: check_target_apps),
    item('Change Target Apps', open_target_apps_editor),
    item('Close', action2)
)
icon = pystray.Icon("name", imageG, "CPUPowerManager", menu)

set_eco_mode()
editor_thread = threading.Thread(target=run_editor_ui, daemon=True)
monitor_thread = threading.Thread(target=monitor_apps, daemon=True)
editor_thread.start()
monitor_thread.start()
icon.run()
editor_queue.put("stop")
stop_event.set()
editor_thread.join(timeout=1)
monitor_thread.join(timeout=1)

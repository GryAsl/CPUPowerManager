from pystray import MenuItem as item
import subprocess
import threading
import pystray
import PIL.Image


ECO_PLAN = "a1841308-3541-4fab-bc81-f71556f20b4a"
PERFORMANCE_PLAN = "8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c"
TARGET_EXES = {"GitHubDesktop.exe", "MSIAfterburner.exe"}

imageG = PIL.Image.open("green.png")
imageR = PIL.Image.open("red.png")
eco_mode = True
stop_event = threading.Event()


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
    result = subprocess.run(["tasklist"], capture_output=True, text=True)
    tasklist_output = result.stdout.casefold()

    return any(exe.casefold() in tasklist_output for exe in TARGET_EXES)


def monitor_apps():
    while not stop_event.is_set():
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

def action2():
    stop_event.set()
    icon.stop()


menu = (item('ChangeMode', action,default=True,visible=False), item('Close', action2))
icon = pystray.Icon("name", imageG, "CPUPowerManager", menu)

set_eco_mode()
monitor_thread = threading.Thread(target=monitor_apps, daemon=True)
monitor_thread.start()
icon.run()
stop_event.set()
monitor_thread.join(timeout=1)

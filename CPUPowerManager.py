from pystray import MenuItem as item
import os
import pystray
import PIL.Image


image = PIL.Image.open("green.png")
image2 = PIL.Image.open("red.png")
os.popen("powercfg /s a1841308-3541-4fab-bc81-f71556f20b4a")

def action():
    if(icon.icon == PIL.Image.open("green.png")):
        icon.icon = PIL.Image.open("red.png")
        os.popen("powercfg /s 8c5e7fda-e8bf-4a96-9a85-a6e23a8c635c")
    else:
        icon.icon = PIL.Image.open("green.png")
        os.popen("powercfg /s a1841308-3541-4fab-bc81-f71556f20b4a")

def action2():
    icon.stop()


menu = (item('Degistir', action,default=True,visible=False), item('Kapat', action2))
icon = pystray.Icon("name", image, "CPUBoostManager", menu)

icon.run()

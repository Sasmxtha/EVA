import ctypes
from ctypes.wintypes import MSG
from PySide6.QtWidgets import QApplication

class Shortcut:
    def register(self,combo):
        if QApplication.platformName()!="windows":
            return True
        self.unregister()
        mods,key={"Ctrl+Space":(2,32),"Ctrl+Alt+E":(3,69),"Alt+Space":(1,32),"Ctrl+Shift+Space":(6,32)}[combo]
        return ctypes.windll.user32.RegisterHotKey(int(self.winId()),51,mods|0x4000,key)

    def unregister(self):
        if QApplication.platformName()=="windows":
            ctypes.windll.user32.UnregisterHotKey(int(self.winId()),51)

    def nativeEvent(self,kind,message):
        if MSG.from_address(int(message)).message==0x312:
            self.toggle_box()
            return True,0
        return False,0

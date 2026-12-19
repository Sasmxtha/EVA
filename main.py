import sys
from PySide6.QtWidgets import QApplication
from ui.main_window import Elara

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Eva")
    if "--enable-startup" in sys.argv:
        from config.settings import load,save
        prefs=load()
        save(prefs | {"Start with Windows":False},prefs | {"Start with Windows":True})
        sys.exit(0)
    if sys.platform=="win32" and "--self-test" not in sys.argv:
        import ctypes
        kernel=ctypes.WinDLL("kernel32",use_last_error=True)
        kernel.CreateMutexW.restype=ctypes.c_void_p
        guard=kernel.CreateMutexW(None,False,"Local\\ElaraKittyDesktop")
        if guard and ctypes.get_last_error()==183:
            sys.exit(0)
    app.setQuitOnLastWindowClosed(False)
    window = Elara()
    window.start_pet()
    if "--idle-test" in sys.argv:
        from PySide6.QtCore import QTimer
        QTimer.singleShot(24000,window.close)
    if "--self-test" in sys.argv:
        from PySide6.QtCore import QTimer
        def smoke():
            from ui.settings_window import Settings
            try:
                if window.pet.art.running.isNull() or window.pet.art.poses.isNull() or window.pet.art.groom.isNull():
                    raise RuntimeError("Missing kitten artwork")
                if window.isVisible() or not window.pet.isVisible() or window.pet.pix.isNull():
                    raise RuntimeError("Kitten startup failed")
                window.toggle_box()
                if not window.isVisible():
                    raise RuntimeError("Shortcut failed")
                window.close_box.click()
                if window.isVisible() or not window.pet.isVisible():
                    raise RuntimeError("Closing commands hid the kitten")
                window.pet.burrow.begin()
                window.toggle_box()
                if window.pet.motion or not window.pet.isVisible():
                    raise RuntimeError("Kitty recall failed")
                from winrt.windows.media.control import GlobalSystemMediaTransportControlsSessionManager
                from companion.planner import parse
                if parse("set a timer for 5 minutes")!=("start","timer",300):
                    raise ValueError("Timer check failed")
                if parse("type start timer") is not None:
                    raise ValueError("Unexpected timer command")
                import faster_whisper, sounddevice, pyttsx3, pyautogui, mss
                Settings(window,window.settings)
                window.settings["Voice output"]=False
                window.field.setText("What time is it?")
                window.submit()
                import tempfile,threading,wave
                from pathlib import Path
                from voice.text_to_speech import speak
                with tempfile.TemporaryDirectory() as folder:
                    from storage.notebook import append
                    append("Notebook test",Path(folder))
                    append("Second entry",Path(folder))
                    window.pet.open_panel()
                    window.pet.panel.hide()
                    window.pet.groom_paws()
                    window.pet.grab()
                    window.pet.stop_motion()
                    for activity in ("work","nap","juice"):
                        window.pet.play_scene(activity)
                        if window.pet.grab().isNull():
                            raise RuntimeError("Missing activity")
                    window.pet.thought.place()
                    window.pet.thought.frame=12
                    window.pet.thought.grab()
                    window.companion.notify("Water break","Time for a glass of water.")
                    if window.companion.toast.grab().isNull():
                        raise RuntimeError("Missing reminder cloud")
                    window.companion.dismiss()
                    path=Path(folder)/"time.wav"
                    speak(window.result.text(),window.settings,threading.Event(),path)
                    with wave.open(str(path)) as audio:
                        samples=audio.readframes(audio.getnframes())
                code = 0 if any(samples) and window.intent=="answer_question" and window.tray.isVisible() else 1
            except Exception as e:
                from utils.paths import DATA
                (DATA/"smoke-error.txt").write_text(type(e).__name__+" "+str(e))
                code = 2
            window.close()
            app.exit(code)
        QTimer.singleShot(100,smoke)
    sys.exit(app.exec())

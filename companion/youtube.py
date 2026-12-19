"""Match a foreground video and browser. Only explicit clicks may request tab closure."""
import ctypes
import re
import time

def foreground():
    from ctypes import wintypes
    user=ctypes.windll.user32
    kernel=ctypes.windll.kernel32
    user.GetForegroundWindow.restype=wintypes.HWND
    window=user.GetForegroundWindow()
    title=ctypes.create_unicode_buffer(1024)
    user.GetWindowTextW(wintypes.HWND(window),title,len(title))
    match=re.match(r"^(?:\(\d+\) )?(.+?) - YouTube(?:$| [\-—–|] )",title.value,re.I)
    if not match:
        return None
    pid=wintypes.DWORD()
    user.GetWindowThreadProcessId(wintypes.HWND(window),ctypes.byref(pid))
    kernel.OpenProcess.restype=wintypes.HANDLE
    handle=kernel.OpenProcess(0x1000,False,pid.value)
    if not handle:
        return None
    path=ctypes.create_unicode_buffer(1024)
    length=wintypes.DWORD(len(path))
    try:
        if not kernel.QueryFullProcessImageNameW(wintypes.HANDLE(handle),0,path,ctypes.byref(length)):
            return None
    finally:
        kernel.CloseHandle(wintypes.HANDLE(handle))
    browser=path.value.lower().split("\\")[-1].removesuffix(".exe")
    if browser in ("chrome","msedge","firefox","brave","opera","vivaldi"):
        return browser,match[1].strip().casefold()

def video_target(tab):
    if foreground()==tab:
        return ctypes.windll.user32.GetForegroundWindow(),tab

def close_matching(target):
    import pyautogui
    user=ctypes.windll.user32
    if any(user.GetAsyncKeyState(k)&0x8000 for k in (16,17,18,91,92)):
        return False
    if target!=video_target(target[1]):
        return False
    try:
        pyautogui.hotkey("ctrl","w",_pause=False)
        return True
    except pyautogui.FailSafeException:
        return False

def matches(tab,app,title):
    browser,video=tab
    ids={"msedge":("msedge","microsoftedge"),"chrome":("chrome",)}
    return any(x in app.lower() for x in ids.get(browser,(browser,))) and video==title.strip().casefold()

async def inspect_session(tab,pause):
    from winrt.windows.media.control import (GlobalSystemMediaTransportControlsSessionManager as Manager,
        GlobalSystemMediaTransportControlsSessionPlaybackStatus as Playback)
    manager=await Manager.request_async()
    found=[]
    for session in manager.get_sessions():
        props=await session.try_get_media_properties_async()
        if props and matches(tab,session.source_app_user_model_id,props.title):
            found.append(session)
    if len(found)!=1:
        return "unknown"
    session=found[0]
    if session.get_playback_info().playback_status!=Playback.PLAYING:
        return "idle"
    if not pause():
        return "playing"
    if foreground()!=tab:
        return "idle"
    return "paused" if await session.try_pause_async() else "blocked"

def probe(tab,pause):
    import asyncio
    return asyncio.run(asyncio.wait_for(inspect_session(tab,pause),5))

class Watch:
    def __init__(self):
        self.total=0
        self.last=None
        self.next_notice=0

    def count(self,state,now):
        if state in ("playing","unknown"):
            if self.last is not None and now-self.last<=35:
                self.total+=now-self.last
            self.last=now
        else:
            self.last=None
            if state=="paused":
                self.total=0

    def reached(self,limit,focus,now):
        return focus or (limit>0 and self.total>=60*limit)

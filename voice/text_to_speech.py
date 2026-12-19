import threading

lock=threading.Lock()

def speak(text,settings,stop,output=None):
    import pythoncom
    with lock:
        if stop.is_set():
            return
        pythoncom.CoInitialize()
        try:
            play(text,settings,stop,output)
        finally:
            pythoncom.CoUninitialize()

def play(text,settings,stop,output):
    from win32com.client.dynamic import Dispatch
    voice=Dispatch("SAPI.SpVoice")
    voice.Rate=round((settings["Words per minute"]-175)/15)
    voice.Volume=settings["Volume"]
    stream=None
    if output:
        stream=Dispatch("SAPI.SpFileStream")
        stream.Open(str(output),3,False)
        voice.AudioOutputStream=stream
    try:
        # Async + plain text, so a model response cannot inject SAPI markup.
        voice.Speak(text[:1500],17)
        while not voice.WaitUntilDone(40):
            if stop.is_set():
                voice.Speak("",3)
                break
    finally:
        if stream:
            stream.Close()

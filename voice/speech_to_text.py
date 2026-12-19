import time

def devices():
    try:
        import sounddevice as sd
        return [str(i)+" · "+d["name"] for i,d in enumerate(sd.query_devices())
                if d["max_input_channels"]]
    except Exception:
        return []

def listen(settings, stop, state):
    try:
        import sounddevice as sd
        import numpy as np
        device = settings["Microphone"]
        index = None if device == "Default" else int(device.split()[0])
        rate = int(sd.query_devices(index,"input")["default_samplerate"])
        chunks = []
        with sd.InputStream(device=index, samplerate=rate, channels=1, dtype="float32") as stream:
            start = last = time.monotonic()
            heard = False
            while not stop.is_set() and time.monotonic()-start < 30:
                data,_ = stream.read(rate//10)
                chunks.append(data[:,0].copy())
                if np.sqrt(np.mean(data**2)) > .008:
                    last = time.monotonic()
                    heard = True
                if time.monotonic()-last > (settings["Silence seconds"] if heard else 7):
                    break
    except Exception:
        raise ValueError("Microphone unavailable. Check Windows permissions and input device or type a command.")
    if not heard:
        raise ValueError("No speech detected. Try again or type a command.")
    state("Transcribing")
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel(settings["Whisper"],device="cpu",compute_type="int8",cpu_threads=2)
        samples = np.concatenate(chunks)
        audio = np.interp(np.arange(0,len(samples),rate/16000),np.arange(len(samples)),samples)
        segments,_ = model.transcribe(audio.astype("float32"),beam_size=1)
        result = "".join(s.text for s in segments).strip()
        if result:
            return result
    except Exception:
        pass
    raise ValueError("Transcription failed. Install faster-whisper and connect for the first model download.")

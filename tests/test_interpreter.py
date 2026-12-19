import unittest,json,threading
from unittest.mock import patch
from ai.schemas import command,parse
from ai.command_interpreter import interpret,local
from voice.speech_to_text import listen

class Interpreter(unittest.TestCase):
    def test_json(self):
        d=command("show_help")
        self.assertEqual(parse(json.dumps(d)),d)
        for invalid in [d|{"intent":"shell"},d|{"requires_confirmation":1},d|{"extra":1},d|{"parameters":{"script":"x"}},{}]:
            with self.assertRaises(ValueError):
                parse(json.dumps(invalid))

    def test_offline(self):
        self.assertEqual(local("Open Notepad and type meeting notes")["target"],"@Notepad:meeting notes")
        self.assertEqual(local("Press Ctrl+C")["intent"],"press_hotkey")
        with self.assertRaises(ValueError):
            interpret("run terminal",{"Provider":"Offline"})

    @patch("ai.command_interpreter.chat",return_value="bad")
    def test_retry(self,m):
        with self.assertRaisesRegex(ValueError,"rephrase"):
            interpret("unknown",{"Provider":"AI"})
        self.assertEqual(m.call_count,2)

    @patch("urllib.request.build_opener",side_effect=OSError)
    def test_api(self,m):
        with self.assertRaisesRegex(ValueError,"AI service unavailable"):
            interpret("unknown",{"Provider":"AI","Model":"test"})

    @patch("sounddevice.query_devices",side_effect=OSError)
    def test_voice(self,m):
        with self.assertRaisesRegex(ValueError,"Microphone unavailable"):
            listen({"Microphone":"Default"},threading.Event(),print)

    @patch("faster_whisper.WhisperModel",side_effect=RuntimeError("Unavailable"))
    @patch("sounddevice.InputStream")
    @patch("sounddevice.query_devices",return_value={"default_samplerate":16000})
    def test_transcription_failure(self,device,stream,model):
        import numpy as np
        stop=threading.Event()
        states=[]
        def sample(size):
            stop.set()
            return np.full((size,1),0.1,dtype="float32"),False
        stream.return_value.__enter__.return_value.read.side_effect=sample
        with self.assertRaisesRegex(ValueError,"Transcription failed"):
            listen({"Microphone":"Default","Whisper":"tiny","Silence seconds":1},stop,states.append)
        self.assertEqual(states,["Transcribing"])
        model.assert_called_once()

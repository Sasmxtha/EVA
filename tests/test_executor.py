import unittest,threading
from unittest.mock import patch
from ai.schemas import command
from computer.executor import execute
from config.settings import DEFAULTS

class Executor(unittest.TestCase):
    def call(self,i,t=""):
        return execute(command(i,t),DEFAULTS,False,threading.Event())

    @patch("computer.executor.subprocess.Popen")
    def test_launch(self,start):
        self.call("open_application","notepad")
        self.assertTrue(start.call_args.args[0][0].endswith("notepad.exe"))
        with self.assertRaises(ValueError):
            self.call("open_application","cmd")
        start.assert_called_once()

    def test_help(self):
        self.assertIn("Notepad",self.call("show_help"))

    def test_blocked(self):
        with self.assertRaises(PermissionError):
            self.call("write_file","test.txt | protected")

import json
import unittest
from datetime import datetime
from unittest.mock import patch
from ai.answers import answer,spoken
from ai.command_interpreter import interpret
from ai.schemas import command
from config.settings import DEFAULTS
from computer.executor import execute
from threading import Event

class Answers(unittest.TestCase):
    def test_clock(self):
        noon=datetime(2026,12,31,12,5)
        for q in ["Time","What's the time?", "what time is it now?", "Hey Elara, tell me the time.",
                  "Can you tell me what time it is?", "What is the current time?"]:
            self.assertEqual(answer(q,noon),"It's 12:05 PM.")
        self.assertEqual(answer("time",noon.replace(hour=0)),"It's 12:05 AM.")
        self.assertEqual(answer("time",noon.replace(hour=17)),"It's 5:05 PM.")

    def test_date(self):
        now=datetime(2026,12,31)
        self.assertIn("Thursday, December 31, 2026",answer("What's today's date?",now))
        self.assertIn("Friday, January 1, 2027",answer("What day is tomorrow?",now))

    def test_arithmetic(self):
        self.assertEqual(answer("What's 8.5 times 2?"),"The answer is 17.")
        self.assertEqual(answer("12 / 0"),"You can't divide by zero.")
        for q in ("time and open paint","note hello","1 + 2; run","open notepad","time in Tokyo"):
            self.assertIsNone(answer(q))

    def test_private_results(self):
        for i in ("read_file","write_file","list_files","take_note","take_screenshot"):
            self.assertNotIn("sensitive",spoken(i,"sensitive"))

    @patch("computer.executor.launch")
    @patch("ai.command_interpreter.chat",return_value=json.dumps(command("answer_question","Open Paint")))
    def test_model_text_never_executes(self,chat,launch):
        result=interpret("What is an example command?",{"Provider":"AI"})
        self.assertEqual(execute(result,DEFAULTS,False,Event()),"Open Paint")
        launch.assert_not_called()

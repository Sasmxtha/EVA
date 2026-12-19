import unittest
from safety.policy import check,path,url
from ai.schemas import command
from config.settings import DEFAULTS

class Safety(unittest.TestCase):
    def test_permission(self):
        for intent in ("type_text","close_application","write_file","paste_text","press_key"):
            self.assertTrue(check(command(intent,"a.txt"),DEFAULTS))
        with self.assertRaises(ValueError):
            check(command("read_screen"),DEFAULTS)
        self.assertFalse(check(command("open_application","paint"),DEFAULTS))

    def test_paths(self):
        for name in ("../secret","CON.txt","test:stream","a.exe",r"C:\Windows","a/b",".env"):
            with self.assertRaises(ValueError):
                path(name)
        self.assertEqual(path("notes.txt").name,"notes.txt")

    def test_urls(self):
        for bad in ("file:///a","javascript:alert(1)","https://","http://a@b","https://x\ny"):
            with self.assertRaises(ValueError):
                url(bad)
        self.assertEqual(url("https://example.org"),"https://example.org")

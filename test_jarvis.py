import unittest
from jarvis import parse


class ParseTest(unittest.TestCase):
    def test_artist(self):
        self.assertEqual(parse("Джарвис, поставь песню мадкида"), ("madk1d", True))

    def test_track(self):
        self.assertEqual(parse("джарвис включи трек кукушка"), ("кукушка", False))

    def test_without_name(self):
        self.assertIsNone(parse("поставь песню мадкида"))

    def test_other_speech(self):
        self.assertIsNone(parse("джарвис привет"))


if __name__ == "__main__":
    unittest.main()

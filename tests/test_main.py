import os
import sys
import unittest
import xml.etree.ElementTree as xml_et

sys.path.insert(
    0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src"))
)

from main import SyntaxErr, translate_to_xml

class TestConfigTranslator(unittest.TestCase):
    def test_numbers_and_strings(self):
        src = '[ num => -12.5e+2, text => @"Привет мир" ]'
        root = xml_et.fromstring(translate_to_xml(src))
        self.assertEqual(root.find("num").text, "-12.5e+2")
        self.assertEqual(root.find("text").text, "Привет мир")

    def test_arrays_and_nesting(self):
        src = "list( 1e1, list( 2e2, 3e3 ), [ a => 4e4 ] )"
        root = xml_et.fromstring(translate_to_xml(src))
        items = root.findall("item")
        self.assertEqual(len(items), 3)
        self.assertEqual(items[0].text, "1e1")
        self.assertEqual(items[1].findall("item")[1].text, "3e3")
        self.assertEqual(items[2].find("a").text, "4e4")

    def test_constants_declaration_and_eval(self):
        src = (
            'var host @"localhost"\nvar p 8.0e3\n'
            '[ h => #{host}, port => #{p} ]'
        )
        root = xml_et.fromstring(translate_to_xml(src))
        self.assertEqual(root.find("h").text, "localhost")
        self.assertEqual(root.find("port").text, "8.0e3")

    def test_syntax_errors(self):
        with self.assertRaises(SyntaxErr):
            translate_to_xml("[ bad_number => 123 ]")
        with self.assertRaises(SyntaxErr):
            translate_to_xml("[ ref => #{unknown_var} ]")
        with self.assertRaises(SyntaxErr):
            translate_to_xml("[ unclosed => 1e1")

if __name__ == "__main__":
    unittest.main()
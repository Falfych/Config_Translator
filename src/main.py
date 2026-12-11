import sys
import re
import argparse
import xml.etree.ElementTree as xml_et

EXIT_ERROR = 1
SLICE_OFFSET = 2
TAIL_OFFSET = -1

TOKEN_SPECS = [
    ("NUMBER", r"[+-]?\d+\.?\d*[eE][+-]?\d+"),
    ("STRING", r'@"[^"]*"'),
    ("ARROW", r"=>"),
    ("CONST_REF", r"#\{[_a-zA-Z]+\}"),
    ("LBRACKET", r"\["),
    ("RBRACKET", r"\]"),
    ("LPAREN", r"\("),
    ("RPAREN", r"\)"),
    ("COMMA", r","),
    ("VAR", r"\bvar\b"),
    ("LIST", r"\blist\b"),
    ("NAME", r"[_a-zA-Z]+"),
    ("NEWLINE", r"\n"),
    ("SKIP", r"[ \t\r]+"),
    ("MISMATCH", r".")
]

class SyntaxErr(Exception):
    pass

def tokenize(text: str) -> list:
    parts = [f"(?P<{name}>{pattern})" for name, pattern in TOKEN_SPECS]
    master_re = re.compile("|".join(parts))
    tokens = []
    line_num = 1
    for match in master_re.finditer(text):
        kind = match.lastgroup
        val = match.group()
        if kind == "NEWLINE":
            line_num += 1
        elif kind == "SKIP":
            continue
        elif kind == "MISMATCH":
            raise SyntaxErr(f"Строка {line_num}: неверный символ '{val}'")
        else:
            tokens.append((kind, val, line_num))
    return tokens

class Parser:
    def __init__(self, tokens: list):
        self.tokens = tokens
        self.pos = 0
        self.constants = {}

    def peek(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return None

    def consume(self, expected: str = None):
        tok = self.peek()
        if tok is None:
            raise SyntaxErr("Неожиданный конец файла")
        if expected and tok[0] != expected:
            msg = f"Строка {tok[2]}: ждали {expected}, получили {tok[0]}"
            raise SyntaxErr(msg)
        self.pos += 1
        return tok

    def parse(self):
        while self.peek() and self.peek()[0] == "VAR":
            self.parse_var()
        if self.peek() is None:
            raise SyntaxErr("Отсутствует корневое значение конфигурации")
        result = self.parse_value()
        if self.peek() is not None:
            tok = self.peek()
            raise SyntaxErr(f"Строка {tok[2]}: лишний токен '{tok[1]}'")
        return result

    def parse_var(self):
        self.consume("VAR")
        name_tok = self.consume("NAME")
        val = self.parse_value()
        self.constants[name_tok[1]] = val

    def parse_value(self):
        tok = self.peek()
        if tok is None:
            raise SyntaxErr("Ожидалось значение, но файл закончился")
        kind, val, line = tok
        if kind == "NUMBER":
            self.consume("NUMBER")
            return val
        if kind == "STRING":
            self.consume("STRING")
            return val[SLICE_OFFSET:TAIL_OFFSET]
        if kind == "CONST_REF":
            return self.parse_const_ref()
        if kind == "LIST":
            return self.parse_list()
        if kind == "LBRACKET":
            return self.parse_dict()
        raise SyntaxErr(f"Строка {line}: недопустимое значение '{val}'")

    def parse_const_ref(self):
        tok = self.consume("CONST_REF")
        name = tok[1][SLICE_OFFSET:TAIL_OFFSET]
        if name not in self.constants:
            raise SyntaxErr(f"Строка {tok[2]}: неизвестная константа '{name}'")
        return self.constants[name]

    def parse_list(self) -> list:
        self.consume("LIST")
        self.consume("LPAREN")
        items = []
        if self.peek() and self.peek()[0] != "RPAREN":
            items.append(self.parse_value())
            while self.peek() and self.peek()[0] == "COMMA":
                self.consume("COMMA")
                if self.peek() and self.peek()[0] == "RPAREN":
                    break
                items.append(self.parse_value())
        self.consume("RPAREN")
        return items

    def parse_dict(self) -> dict:
        self.consume("LBRACKET")
        mapping = {}
        while self.peek() and self.peek()[0] != "RBRACKET":
            key_tok = self.consume("NAME")
            self.consume("ARROW")
            mapping[key_tok[1]] = self.parse_value()
            if self.peek() and self.peek()[0] == "COMMA":
                self.consume("COMMA")
            else:
                break
        self.consume("RBRACKET")
        return mapping

def build_xml_node(tag: str, value) -> xml_et.Element:
    elem = xml_et.Element(tag)
    if isinstance(value, dict):
        for k, v in value.items():
            elem.append(build_xml_node(k, v))
    elif isinstance(value, list):
        for item in value:
            elem.append(build_xml_node("item", item))
    else:
        elem.text = str(value)
    return elem

def translate_to_xml(source: str) -> str:
    tokens = tokenize(source)
    parsed = Parser(tokens).parse()
    root = build_xml_node("config", parsed)
    xml_et.indent(root, space="    ")
    return xml_et.tostring(root, encoding="unicode")

def main():
    parser = argparse.ArgumentParser(description="Транслятор в XML.")
    parser.add_argument("-i", "--input", required=True, help="Входной файл")
    args = parser.parse_args()

    try:
        with open(args.input, "r", encoding="utf-8") as f:
            content = f.read()
        print(translate_to_xml(content))
    except FileNotFoundError:
        print(f"Ошибка: файл '{args.input}' не найден.", file=sys.stderr)
        sys.exit(EXIT_ERROR)
    except SyntaxErr as err:
        print(f"Синтаксическая ошибка: {err}", file=sys.stderr)
        sys.exit(EXIT_ERROR)

if __name__ == "__main__":
    main()
import json


class IncompleteJSON(Exception):
    pass


class InvalidJSON(Exception):
    pass


class JSONParser:
    def __init__(self, text: str) -> None:
        self.text = text
        self.pos = 0

    def skip_whitespace(self) -> None:
        while self.pos < len(self.text) and self.text[self.pos] in " \t\n\r":
            self.pos += 1

    def expect(self, char: str) -> None:
        if self.pos >= len(self.text):
            raise IncompleteJSON
        if self.text[self.pos] != char:
            raise InvalidJSON
        self.pos += 1

    def parse_string(self) -> None:
        self.expect('"')
        while self.pos < len(self.text):
            char = self.text[self.pos]
            self.pos += 1

            if char == '"':
                return
            if char == "\\":
                if self.pos >= len(self.text):
                    raise IncompleteJSON
                escaped = self.text[self.pos]
                self.pos += 1
                if escaped not in '"\\/bfnrtu':
                    raise InvalidJSON
                if escaped == "u":
                    for _ in range(4):
                        if self.pos >= len(self.text):
                            raise IncompleteJSON
                        if self.text[self.pos] not in "0123456789abcdefABCDEF":
                            raise InvalidJSON
                        self.pos += 1
            elif ord(char) < 32:
                raise InvalidJSON

        raise IncompleteJSON

    def parse_number(self) -> None:
        start = self.pos

        if self.text[self.pos] == "-":
            self.pos += 1
            if self.pos >= len(self.text):
                raise IncompleteJSON

        if self.text[self.pos] == "0":
            self.pos += 1
        elif self.text[self.pos] in "123456789":
            while self.pos < len(self.text) and self.text[self.pos].isdigit():
                self.pos += 1
        else:
            raise InvalidJSON

        if self.pos < len(self.text) and self.text[self.pos] == ".":
            self.pos += 1
            if self.pos >= len(self.text):
                raise IncompleteJSON
            if not self.text[self.pos].isdigit():
                raise InvalidJSON
            while self.pos < len(self.text) and self.text[self.pos].isdigit():
                self.pos += 1

        if self.pos < len(self.text) and self.text[self.pos] in "eE":
            self.pos += 1
            if self.pos < len(self.text) and self.text[self.pos] in "+-":
                self.pos += 1
            if self.pos >= len(self.text):
                raise IncompleteJSON
            if not self.text[self.pos].isdigit():
                raise InvalidJSON
            while self.pos < len(self.text) and self.text[self.pos].isdigit():
                self.pos += 1

        if self.pos == start:
            raise InvalidJSON

    def parse_literal(self, literal: str) -> None:
        remaining = self.text[self.pos:]
        common = min(len(remaining), len(literal))

        if remaining[:common] != literal[:common]:
            raise InvalidJSON
        if len(remaining) < len(literal):
            self.pos = len(self.text)
            raise IncompleteJSON

        self.pos += len(literal)

    def parse_value(self) -> None:
        self.skip_whitespace()
        if self.pos >= len(self.text):
            raise IncompleteJSON

        char = self.text[self.pos]

        if char == '"':
            self.parse_string()
        elif char == "{":
            self.parse_object()
        elif char == "[":
            self.parse_array()
        elif char == "t":
            self.parse_literal("true")
        elif char == "f":
            self.parse_literal("false")
        elif char == "n":
            self.parse_literal("null")
        elif char == "-" or char.isdigit():
            self.parse_number()
        else:
            raise InvalidJSON

    def parse_object(self) -> None:
        self.expect("{")
        self.skip_whitespace()

        if self.pos < len(self.text) and self.text[self.pos] == "}":
            self.pos += 1
            return

        self.parse_string()
        self.skip_whitespace()
        self.expect(":")
        self.parse_value()
        self.skip_whitespace()

        while self.pos < len(self.text) and self.text[self.pos] == ",":
            self.pos += 1
            self.skip_whitespace()
            self.parse_string()
            self.skip_whitespace()
            self.expect(":")
            self.parse_value()
            self.skip_whitespace()

        self.expect("}")

    def parse_array(self) -> None:
        self.expect("[")
        self.skip_whitespace()

        if self.pos < len(self.text) and self.text[self.pos] == "]":
            self.pos += 1
            return

        self.parse_value()
        self.skip_whitespace()

        while self.pos < len(self.text) and self.text[self.pos] == ",":
            self.pos += 1
            self.parse_value()
            self.skip_whitespace()

        self.expect("]")


def check_json(text: str) -> str:
    try:
        json.loads(text)
        return "complete"
    except json.JSONDecodeError:
        pass
    parser = JSONParser(text)
    try:
        parser.skip_whitespace()
        parser.parse_value()
        parser.skip_whitespace()
        if parser.pos == len(text):
            return "complete"
        return "invalid"
    except IncompleteJSON:
        return "prefix"
    except InvalidJSON:
        return "invalid"


def validate(text: str, function_definition: list[dict]) -> bool:
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return False

    return validate_data(data, function_definition)


def validate_data(data: dict, function_definition: list[dict]) -> bool:
    if not isinstance(data, dict):
        return False

    keys = set(data)
    if keys not in (
        {"name", "parameters"},
        {"prompt", "name", "parameters"},
    ):
        return False

    if "prompt" in data and not isinstance(data["prompt"], str):
        return False
    if not isinstance(data["name"], str):
        return False
    if not isinstance(data["parameters"], dict):
        return False

    function_e = None
    for function in function_definition:
        if function["name"] == data["name"]:
            function_e = function
            break

    if function_e is None:
        return False

    parameters = function_e["parameters"]
    actual = data["parameters"]

    if set(actual) != set(parameters):
        return False

    for name, definition in parameters.items():
        value = actual[name]
        expected_type = definition["type"]

        if expected_type == "number":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return False
            actual[name] = float(value)
        elif expected_type == "string":
            if not isinstance(value, str):
                return False
        elif expected_type == "boolean":
            if not isinstance(value, bool):
                return False
        else:
            return False

    return True


def check_function_call(text: str, function_def: list[dict]) -> str:
    status = check_json(text)
    if status == "invalid":
        return "invalid"
    if status == "complete":
        if validate(text, function_def):
            return "complete"
        return "invalid"
    decoder = json.JSONDecoder()
    data = {}
    pos = 0
    while pos < len(text) and text[pos] in " \t\n\r":
        pos += 1
    if pos >= len(text) or text[pos] != "{":
        return "prefix"
    pos += 1
    while pos < len(text):
        while pos < len(text) and text[pos] in " \t\n\r":
            pos += 1
        if pos >= len(text) or text[pos] == "}":
            break
        try:
            key, end = decoder.raw_decode(text, pos)
        except json.JSONDecodeError:
            break
        if not isinstance(key, str):
            return "invalid"
        pos = end
        while pos < len(text) and text[pos] in " \t\n\r":
            pos += 1
        if pos >= len(text):
            break
        if text[pos] != ":":
            return "invalid"
        pos += 1
        while pos < len(text) and text[pos] in " \t\n\r":
            pos += 1
        try:
            value, end = decoder.raw_decode(text, pos)
        except json.JSONDecodeError:
            break
        if end < len(text) and text[end] not in " \t\n\r,}":
            break
        if key in data:
            return "invalid"
        data[key] = value
        pos = end
        while pos < len(text) and text[pos] in " \t\n\r":
            pos += 1
        if pos < len(text) and text[pos] == ",":
            pos += 1
            continue
        break
    allowed_keys = {"prompt", "name", "parameters"}
    if any(key not in allowed_keys for key in data):
        return "invalid"
    if "prompt" in data and not isinstance(data["prompt"], str):
        return "invalid"
    if "name" in data:
        name = data["name"]
        if not isinstance(name, str):
            return "invalid"
        known_names = [function["name"] for function in function_def]
        if not any(function_name.startswith(name)
                   for function_name in known_names):
            return "invalid"
    if "parameters" in data:
        if not isinstance(data["parameters"], dict):
            return "invalid"
    if "name" in data and "parameters" in data:
        function = next(
            (item for item in function_def
             if item["name"] == data["name"]), None)
        if function is None:
            return "invalid"
        expected = function["parameters"]
        for key, value in data["parameters"].items():
            if key not in expected:
                return "invalid"
            expected_type = expected[key]["type"]
            if expected_type == "number":
                if isinstance(value, bool) or not (
                        isinstance(value, (int, float))):
                    return "invalid"
            elif expected_type == "string":
                if not isinstance(value, str):
                    return "invalid"
            elif expected_type == "boolean":
                if not isinstance(value, bool):
                    return "invalid"
            else:
                return "invalid"
    return "prefix"

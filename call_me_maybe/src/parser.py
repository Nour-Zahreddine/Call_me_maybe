import json
from src.models import FunctionCalling, FunctionDefinition


def parse_functioncalling(name: str) -> list[FunctionCalling]:
    with open(name, "r") as file:
        # converts json into python becomes a list containing dict
        data = json.load(file)

        test_cases = []
        for item in data:
            test = FunctionCalling(**item)
            test_cases.append(test)
        return test_cases


def parse_functiondefinition(name: str) -> list[FunctionDefinition]:
    with open(name, "r") as file:
        data = json.load(file)

        functions = []
        for item in data:
            test = FunctionDefinition(**item)
            functions.append(test)
        return functions

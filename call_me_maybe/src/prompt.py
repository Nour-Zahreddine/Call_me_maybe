from src.parser import parse_functiondefinition


def build_prompt(functiondef: str, fucntioncall: str) -> str:
    func_def = parse_functiondefinition(functiondef)
    prompt = ""

    for func in func_def:
        prompt += "Function: " + func.name + "\n"
        prompt += "Description: " + func.description + "\n"
        prompt += "Parameters:\n"
        for param in func.parameters:
            prompt += "- " + param + ": " + \
                func.parameters[param]["type"] + "\n"
        prompt += "\n"
    prompt += "USER REQUEST:\n"
    prompt += fucntioncall + "\n\n"
    prompt += "Choose the best function for the user request.\n"
    prompt += 'Return JSON only: {"name":'
    prompt += ' "function_name", "parameters": {}}.\n'
    prompt += "Use the exact function name and actual argument values.\n"
    prompt += "Include each required argument exactly once.\n"

    return prompt

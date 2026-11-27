import os
import argparse
import json
from llm_sdk import Small_LLM_Model
from src.model import LLMModel
from src.prompt import build_prompt
from src.models import FunctionCallResult


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--functions_definition",
        default="data/input/functions_definition.json"
    )
    parser.add_argument(
        "--input",
        default="data/input/function_calling_tests.json"
    )
    parser.add_argument(
        "--output",
        default="data/output/function_calls.json"
    )
    args = parser.parse_args()

    with open(args.input, "r", encoding="utf-8") as file:
        requests = json.load(file)
    with open(args.functions_definition, "r", encoding="utf-8") as file:
        function_definitions = json.load(file)

    os.makedirs(os.path.dirname(args.output) or ".", exist_ok=True)

    model = LLMModel(
        model=Small_LLM_Model(),
        function_def=function_definitions
    )

    results = []
    for index, request in enumerate(requests, start=1):
        print(
            f"Processing request {index}/{len(requests)}: "
            f"{request['prompt']}",
            flush=True
        )
        try:
            prompt = build_prompt(
                args.functions_definition,
                request["prompt"]
            )
            output = model.generate(prompt)
            if not output:
                print(f"  Request {index}: no valid output", flush=True)
                continue

            data = json.loads(output)
            data["prompt"] = request["prompt"]

            for name, value in data["parameters"].items():
                if isinstance(value, (int, float)) and not isinstance(
                        value, bool):
                    data["parameters"][name] = float(value)

            result = FunctionCallResult.model_validate(data)
            results.append(result.model_dump())

            with open(args.output, "w", encoding="utf-8") as file:
                json.dump(results, file, indent=2, ensure_ascii=False)
            print(f"Request {index} completed.", flush=True)
        except Exception as error:
            print(f"  Request {index} failed: {error}", flush=True)

    with open(args.output, "w", encoding="utf-8") as file:
        json.dump(results, file, indent=2, ensure_ascii=False)
    print(f"Results saved to {args.output}", flush=True)


if __name__ == "__main__":
    main()

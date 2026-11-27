*This project has been created as part of the 42 curriculum by nzahredd.*

# callmemaybe

## Description

callmemaybe is a function-calling inference engine built around a small language model. Given a user request in natural language and a set of function definitions, the model generates a valid JSON function call — selecting the right function and filling in the correct parameters.

The core challenge is reliability: raw LLM output is unpredictable, so instead of generating freely and hoping the output is valid JSON, the model is guided token-by-token using constrained decoding. Every candidate token is checked before it is committed, ensuring the output is always a valid (or still-completable) function call.

## Algorithm Explanation

The decoding loop works as follows:

1. The prompt is encoded into a token sequence and fed to the model to get logits.
2. The top-k candidates (k=128) are ranked by logit score.
3. For each candidate token, the current generated sequence plus that token is decoded to text and passed to `check_function_call`.
4. `check_function_call` returns one of three states:
   - `"complete"` — the text is a fully valid, schema-matching function call.
   - `"prefix"` — the text is not yet complete but could still become valid.
   - `"invalid"` — the text cannot possibly become a valid function call.
5. Only `"prefix"` or `"complete"` tokens are accepted. The first such token in ranked order is appended to the sequence.
6. Generation stops when an EOS token is encountered and the output is `"complete"`, or when the output reaches `"complete"` mid-sequence.

`check_function_call` itself is built on a hand-written streaming JSON parser (`JSONParser`) that classifies partial JSON as a valid prefix or invalid, plus a schema validator (`validate_data`) that checks the decoded object against the provided function definitions.

## Design Decisions

- **Hand-written JSON parser over regex:** Regex cannot correctly handle nested structures, escape sequences, or partial input. A recursive-descent parser gives exact prefix/complete/invalid classification at any position in the stream.
- **Top-k filtering before constraint check:** Checking every token in the vocabulary would be too slow. Taking the top 32 by logit score keeps quality high while making the loop fast in practice.
- **Pydantic for I/O models:** `FunctionCalling`, `FunctionDefinition`, and `FunctionCallResult` use Pydantic for parsing and validation of input/output JSON files, keeping that logic out of the main loop.
- **`np.argpartition` for top-k:** Avoids a full sort of the logits array; only the top-k slice is sorted, which is faster for large vocabularies.
- **EOS handled as a special case:** Rather than rejecting EOS outright, the loop checks whether the current generated text is already complete. If it is, generation ends cleanly; if not, EOS is skipped and generation continues.

## Instructions

### Installation

```bash
make install
```

Requires [uv](https://github.com/astral-sh/uv).

### Run

```bash
make run
```

By default, reads from `data/input/function_calling_tests.json` and `data/input/functions_definition.json`, and writes results to `data/output/function_calls.json`.

Custom paths:

```bash
uv run python -m src \
  --input data/input/function_calling_tests.json \
  --functions_definition data/input/functions_definition.json \
  --output data/output/function_calls.json
```

### Lint

```bash
make lint         # standard
make lint-strict  # strict mode
```

## Example Usage

**Input — `functions_definition.json`:**
```json
[
  {
    "name": "get_weather",
    "description": "Returns the weather for a given city.",
    "parameters": {
      "city": { "type": "string" }
    },
    "returns": {}
  }
]
```

**Input — `function_calling_tests.json`:**
```json
[
  { "prompt": "What is the weather in Paris?" }
]
```

**Output — `function_calls.json`:**
```json
[
  {
    "prompt": "What is the weather in Paris?",
    "name": "get_weather",
    "parameters": {
      "city": "Paris"
    }
  }
]
```

## Testing Strategy

The checker is the core of the project and the most testable unit:

- **`check_json`** is tested on valid JSON, truncated JSON at various cut points, and malformed input to verify it returns `"complete"`, `"prefix"`, or `"invalid"` correctly.
- **`validate_data`** is tested against the schema: wrong keys, missing parameters, extra parameters, wrong types, and matching calls.
- **`check_function_call`** is tested end-to-end: complete valid calls, partial prefixes that should be continuable, and invalid strings that should be rejected immediately.
- The decoding loop is validated by running the full pipeline on the provided test cases and verifying every output passes `check_function_call` with `"complete"`.

## Performance Analysis

- **Accuracy:** Constrained decoding guarantees the output is always schema-valid. The main failure mode is the model running out of tokens (`MAX_TOKENS = 80`) before completing the call, which raises a `ValueError`.
- **Speed:** The top-k check loop runs at most 32 constraint checks per token, each of which is a lightweight string parse with no model calls. Latency is dominated by the model's `get_logits_from_input_ids` call.
- **Reliability:** Because invalid tokens are never committed, the output is either a valid function call or an explicit failure — it never silently produces malformed JSON.

## Challenges Faced

- **Partial JSON classification:** Distinguishing a valid prefix from invalid input is non-trivial. A naive approach using `json.loads` only tells you if the string is complete; it cannot tell you whether a truncated string could ever become valid. Writing a streaming parser that correctly handles all JSON edge cases (escape sequences, unicode, nested structures, numbers with exponents) was the most demanding part of the project.
- **EOS handling:** The EOS token needs special treatment — it is not a character in the output, so it must be checked against the already-generated text rather than appended and re-parsed.
- **mypy and llm_sdk:** Since `llm_sdk` is a third-party folder without type stubs, mypy required `MYPYPATH=llm_sdk` to resolve the package correctly and `--follow-imports=silent` to suppress errors from within it.

## Resources

- [JSON specification — RFC 8259](https://datatracker.ietf.org/doc/html/rfc8259)
- [Constrained decoding for structured output](https://arxiv.org/abs/2307.09702)
- [Recursive descent parsing](https://craftinginterpreters.com/parsing-expressions.html)
- [Pydantic documentation](https://docs.pydantic.dev/)
- [uv documentation](https://github.com/astral-sh/uv)

### AI Usage

Claude (Anthropic) was used for:
- Debugging the Makefile (`HF_HOME` shell vs Make syntax, `MYPYPATH` fix for mypy)
- Advising on mypy configuration flags (`--exclude`, `--follow-imports=silent`)
- Generating this README based on the project source code and requirements

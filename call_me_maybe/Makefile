install:
	uv sync

run:
	HF_HOME=$(CURDIR)/huggingface_cache uv run python -m src

debug:
	HF_HOME=$(CURDIR)/huggingface_cache uv run python -m pdb -m src

clean:
	find . -type d -name __pycache__ -exec rm -rf {} +
	rm -rf .mypy_cache .pytest_cache .ruff_cache

lint:
	flake8 . --exclude=llm_sdk,.venv
	MYPYPATH=llm_sdk mypy . --exclude llm_sdk --follow-imports=silent --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs --disable-error-code=assignment

lint-strict:
	flake8 . --exclude=llm_sdk,.venv
	MYPYPATH=llm_sdk mypy . --exclude llm_sdk --follow-imports=silent --strict --disable-error-code=assignment --disable-error-code=type-arg
.PHONY: install run debug clean lint lint-strict

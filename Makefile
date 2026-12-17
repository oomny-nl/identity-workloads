LANGUAGE ?= en
export LANGUAGE
export TRACE_ID
DC = docker compose --progress quiet
.PHONY: demo test down build spire

build:
	@$(DC) build

demo: build
	@$(DC) run --rm lab python demo.py

spire:
	@bash spire/run.sh

test: build
	@$(DC) run --rm lab sh -ec 'ruff check . && ruff format --check . && ty check . && pytest -q'

down:
	@$(DC) down --volumes

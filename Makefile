CONFIG ?= icasa
include configs/$(CONFIG).env
export CONFIG PLAYBOOK EMBEDDINGS

clean:
	docker run --rm -v $(CURDIR)/output:/o -v $(CURDIR)/workspace:/w python:3.14-slim sh -c 'rm -rf /o/* /w/*'

snapshot:
	mkdir -p memory_snapshots/$(CONFIG)
	docker compose build snapshot
	docker compose run --rm snapshot

RUN_TAG := $(if $(STRATEGY),_$(STRATEGY)_r$(ROUND))
ARCHIVE_DIR := runs/$(CONFIG)$(RUN_TAG)_$(shell date +%Y%m%d_%H%M%S)

archive:
	mkdir -p $(ARCHIVE_DIR)
	cp -r output/submission output/run_info.json $(ARCHIVE_DIR)/
	cp -r workspace $(ARCHIVE_DIR)/
	python3 -c 'import json,sys; p,s,r=sys.argv[1:]; d=json.load(open(p)); d.update(strategy=s or None, round=int(r) if r else None); json.dump(d,open(p,"w"),indent=2)' $(ARCHIVE_DIR)/run_info.json "$(STRATEGY)" "$(ROUND)"
	-cp output/questions.json output/playbook_proposals.json $(ARCHIVE_DIR)/
	-cp memory_snapshots/$(CONFIG)/playbook.json $(ARCHIVE_DIR)/playbook_used.json
	@echo "archived to $(ARCHIVE_DIR)"

run: clean snapshot
	docker compose build harness
	docker compose up -d --no-build
	docker compose exec harness python -m src.main
	docker compose exec harness chmod -R a+rX /app/output
	$(MAKE) archive

test:
	mkdir -p memory_snapshots/$(CONFIG)
	docker compose run --rm -v $(CURDIR)/tests:/app/tests:ro harness python -m pytest tests/

test-fast:
	mkdir -p memory_snapshots/$(CONFIG)
	docker compose run --rm -v $(CURDIR)/tests:/app/tests:ro harness python -m pytest tests/ -m"not slow"

.PHONY: obs
OBS_LABEL = $(or $(LABEL),Run)
obs:
	@mkdir -p observability
	@export $$(grep -E "^LANGFUSE_" .env | tr -d "\r" | xargs) && \
		python3 VibeCoded/fetch_trace.py $(if $(TRACE),--trace-id $(TRACE),--latest) -o observability/run_$(OBS_LABEL).json && \
		python3 VibeCoded/trace_actions.py observability/run_$(OBS_LABEL).json --label "$(OBS_LABEL)" -o observability/actions_$(OBS_LABEL).json && \
		python3 VibeCoded/build_viewer.py observability/actions_*.json -o observability/viewer.html
	@$(if $(NOOPEN),:,explorer.exe "$$(wslpath -w observability/viewer.html)") || true
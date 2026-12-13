ifeq ($(OS),Windows_NT)
PY = .venv/Scripts/python.exe
BOOT = python
else
PY = .venv-linux/bin/python
BOOT = python3
endif
.PHONY: setup start eval validate smoke test
setup:
	$(BOOT) setup_local.py
start:
	$(BOOT) setup_local.py start
eval: setup
	$(PY) evaluate.py --name test --split test --ablate
	$(PY) report.py test
	$(PY) audit.py test
validate: setup
	$(PY) evaluate.py --name dev --limit 50 --ablate
	$(PY) report.py dev
	$(PY) audit.py dev
smoke: start
	$(PY) evaluate.py --name smoke --limit 2 --ablate
test:
	$(PY) -m unittest -v
serve: start
	$(PY) viewer.py

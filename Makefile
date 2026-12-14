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
	$(PY) candidate.py test2 test
	$(PY) verify_trace.py test2 --graph
	$(PY) ablate.py test2
	$(PY) reader_eval.py
	$(PY) verify_trace.py test3 --graph
	$(PY) ablate.py test3
validate: setup
	$(PY) evaluate.py --name dev --limit 50 --ablate
	$(PY) report.py dev
	$(PY) audit.py dev
	$(PY) candidate.py dev2 dev
	$(PY) verify_trace.py dev2 --graph
	$(PY) ablate.py dev2
	$(PY) pilot.py
	$(PY) reader_eval.py --dev
	$(PY) verify_trace.py dev3 --graph
	$(PY) ablate.py dev3
smoke: start
	$(PY) evaluate.py --name smoke --limit 2 --ablate
test:
	$(PY) -m unittest -v
serve: start
	$(PY) viewer.py

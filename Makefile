.PHONY: install data demo all test clean

install:
	pip install -r requirements.txt

data:
	python demos/01-land-record-time-machine/src/generate_village.py

demo: data
	streamlit run demos/01-land-record-time-machine/app.py

all:
	@echo "== 02 consultation triage ==" && python demos/02-consultation-triage/src/triage.py
	@echo "== 03 indic register extraction ==" && python demos/03-indic-register-extraction/src/extract.py --pages 4
	@echo "== 04 retrieval floor calibration ==" && python demos/04-policy-doc-qa/src/ask.py --calibrate
	@echo "== 04 grounded answer ==" && python demos/04-policy-doc-qa/src/ask.py "What is the time limit for a certified copy of the Jamabandi?"
	@echo "== 04 refusal ==" && python demos/04-policy-doc-qa/src/ask.py "What is the groundwater extraction limit in Punjab?"
	@echo "== 05 notification diff ==" && python demos/05-notification-diff/src/diffnote.py

test:
	python -m pytest demos/01-land-record-time-machine/tests -q

clean:
	rm -f demos/01-land-record-time-machine/data/village.db
	find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true

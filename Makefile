.PHONY: install data demo all test clean

install:
	pip install -r requirements.txt

data:
	python demos/01-land-record-time-machine/src/generate_village.py
	python demos/08-consultation-coverage/src/generate_responses.py

demo: data
	streamlit run demos/01-land-record-time-machine/app.py

all:
	@echo "== 02 consultation triage ==" && python demos/02-consultation-triage/src/triage.py
	@echo "== 03 indic register extraction ==" && python demos/03-indic-register-extraction/src/extract.py --pages 4
	@echo "== 04 retrieval floor calibration ==" && python demos/04-policy-doc-qa/src/ask.py --calibrate
	@echo "== 04 grounded answer ==" && python demos/04-policy-doc-qa/src/ask.py "What is the time limit for a certified copy of the Jamabandi?"
	@echo "== 04 refusal ==" && python demos/04-policy-doc-qa/src/ask.py "What is the groundwater extraction limit in Punjab?"
	@echo "== 05 notification diff ==" && python demos/05-notification-diff/src/diffnote.py
	@echo "== 06 claim provenance (exits 1 by design) ==" && python demos/06-claim-provenance/src/audit.py || true
	@echo "== 07 eligibility reasoner ==" && python demos/07-eligibility-reasoner/src/eligible.py
	@echo "== 08 consultation coverage ==" && python demos/08-consultation-coverage/src/coverage.py
	@echo "== 09 notification watch ==" && python demos/09-notification-watch/src/watch.py --run 1 --date 2026-12-01 --reset && python demos/09-notification-watch/src/watch.py --run 2 --date 2026-12-08

test:
	python -m pytest demos/*/tests -q

clean:
	rm -f demos/01-land-record-time-machine/data/village.db
	rm -f demos/09-notification-watch/data/state.json
	find . -name __pycache__ -type d -exec rm -rf {} + 2>/dev/null || true

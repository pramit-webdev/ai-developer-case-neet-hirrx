.PHONY: demo test

demo:
	python3 -m pytest -q && python3 run.py

test:
	python3 -m pytest -q
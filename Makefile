.PHONY: doctor pipeline test

doctor:
	python -m src.doctor

pipeline:
	python -m src.pipeline

test:
	pytest

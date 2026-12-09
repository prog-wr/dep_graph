run:
	python src/main.py examples/config.csv

test-run:
	python src/main.py examples/test_config.csv

test:
	python -m unittest discover -s tests

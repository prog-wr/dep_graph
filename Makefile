run:
	python src/main.py examples/config.csv

test-run:
	python src/main.py examples/test_config.csv

test:
	python -m unittest discover -s tests

order:
	python src/main.py examples/config.csv --order

compare:
	python src/compare.py examples/config.csv

d2:
	python src/main.py examples/config.csv --d2

visualize:
	python src/main.py examples/config.csv --visualize

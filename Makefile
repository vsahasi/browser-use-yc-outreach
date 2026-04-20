.PHONY: demo test lint reliability install

install:
	pip install -r requirements.txt
	uvx browser-use install

demo:
	python main.py run --batch W25 --max-companies 5 --no-headless --skip-linkedin --skip-crunchbase --concurrency 3

demo-fast:
	python main.py run --batch W25 --max-companies 5 --no-headless --skip-linkedin --skip-crunchbase --skip-twitter --concurrency 2

test:
	pytest tests/ -v

lint:
	ruff check .

reliability:
	@for i in $$(seq 1 10); do \
		echo "=== Run $$i ===" ; \
		python main.py run --batch W25 --max-companies 5 --output output/reliability/run_$$i ; \
	done

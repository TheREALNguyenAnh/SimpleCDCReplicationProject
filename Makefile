.PHONY: help install test clean docker-up docker-down docker-logs run

help:
	@echo "CDC Replicator - Make Commands"
	@echo "==============================="
	@echo "install       - Install dependencies"
	@echo "test          - Run tests"
	@echo "clean         - Clean up generated files"
	@echo "docker-up     - Start Docker services"
	@echo "docker-down   - Stop Docker services"
	@echo "docker-logs   - View Docker logs"
	@echo "run           - Run CDC replicator locally"

install:
	pip install -r requirements.txt

test:
	python -m pytest tests/ -v

test-unit:
	python -m unittest discover tests

clean:
	find . -type f -name '*.pyc' -delete
	find . -type d -name '__pycache__' -delete
	find . -type f -name '*.dat' -delete
	find . -type f -name '*.log' -delete
	rm -rf build/ dist/ *.egg-info

docker-up:
	docker-compose up -d

docker-down:
	docker-compose down

docker-logs:
	docker-compose logs -f cdc-replicator

docker-rebuild:
	docker-compose down
	docker-compose build --no-cache
	docker-compose up -d

run:
	python run_replicator.py

format:
	black cdc_replicator/ tests/

lint:
	flake8 cdc_replicator/ tests/ --max-line-length=100

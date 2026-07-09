.PHONY: run test docker-up docker-down lint

run:
	uvicorn app.main:app --reload

test:
	pytest

docker-up:
	docker compose up --build

docker-down:
	docker compose down

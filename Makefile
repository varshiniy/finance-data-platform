# Load variables from .env if it exists (LOCALSTACK_AUTH_TOKEN)
ifneq (,$(wildcard .env))
include .env
export
endif

.PHONY: up down status seed pipeline check clean

up:
	@echo "Starting LocalStack..."
	docker start localstack || docker run -d --name localstack -p 4566:4566 -e LOCALSTACK_AUTH_TOKEN=$(LOCALSTACK_AUTH_TOKEN) localstack/localstack
	@echo "Waiting for LocalStack to become healthy..."
	timeout /t 15 /nobreak >NUL
	@echo "Provisioning infrastructure..."
	cd part1_infrastructure && terraform init && terraform apply -auto-approve
	@echo "Running data pipeline..."
	cd part2_pipeline && python orchestrator.py
	@echo "Done. Infrastructure provisioned and pipeline run complete."

status:
	docker ps
	cd part1_infrastructure && terraform output

check:
	cd part1_infrastructure && $(MAKE) check

down:
	docker stop localstack

clean:
	docker rm -f localstack
	cd part1_infrastructure && rm -rf .terraform terraform.tfstate*
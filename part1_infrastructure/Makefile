.PHONY: init fmt fmt-check validate lint plan apply destroy check

init:
	terraform init

fmt:
	terraform fmt -recursive

fmt-check:
	terraform fmt -check -recursive

validate: init
	terraform validate

lint:
	tflint --init
	tflint

check: fmt-check validate lint
	@echo "All checks passed."

plan: init
	terraform plan

apply: init
	terraform apply -auto-approve

destroy:
	terraform destroy -auto-approve
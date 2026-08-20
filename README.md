# Finance Data Platform

A local-first data platform prototype: Terraform provisions multi-tenant S3
infrastructure on LocalStack, and a small PySpark pipeline ingests, validates,
and aggregates daily finance transactions.

## Quick start

```bash
cp .env.example .env
# add your free LocalStack auth token to .env (see note below)

make up
```
- `make up` starts LocalStack container
- Runs `terraform init` + `terraform apply` to provision all S3 buckets and IAM roles 
- Runs the pipeline `(seed → quality gate → transform)` via `orchestrator.py`

## Other targets:

```bash
make check   # terraform fmt -check + validate + tflint
make status  # show running containers + terraform outputs
make down    # stop LocalStack (data is NOT persisted - see trade-offs)
make clean   # remove the container and local Terraform state
```

## LocalStack auth token

LocalStack changed licensing in 2026: the unified `localstack/localstack` image now requires an auth token even for free/community-level features. Sign up for a free Hobby plan at https://app.localstack.cloud (no card required), generate a token, and put it in `.env` (see .env.example). `.env` is git-ignored 

## Prerequisites

- Docker Desktop (with WSL2 backend, on Windows)
- Terraform >= 1.5
- Python 3.12 + pip
- Java 17 (JDK, required by PySpark)
- GNU Make
- A free LocalStack Hobby auth token (see above)

Python dependencies are in `part2_pipeline/requirements.txt` and installed automatically the first time `make up` runs the pipeline (assumes an active virtualenv with `pip install -r part2_pipeline/requirements.txt` already run once - see Setup below).

## Setup (first time only)

```bash
python -m venv .venv
.venv\Scripts\Activate.ps1        # Windows
pip install -r part2_pipeline/requirements.txt
```

## Part 1: Infrastructure

- Multi-tenant by design - `main.tf` uses for_each over a domains list (`variables.tf`), not copy-pasted resource blocks. Adding a 4th domain is a one-line change; Terraform provisions its landing + curated buckets automatically.
- Security baseline on every bucket - SSE-S3 encryption, versioning, full public-access block, and a lifecycle policy (landing expires raw data after 90 days; curated transitions to `STANDARD_IA` after 60 days instead of deleting, since it's the durable analytical layer).
- IAM RBAC - `data_engineer` (full s3:* across every domain bucket) and `finance_analyst` (read-only, scoped to only finance-data-curated, with an explicit Deny on writes as defense-in-depth alongside the allowlist).
- Linting automation - make check runs `terraform fmt -check`,` terraform validate`, and `tflint`  in one command.

## Part 2: Pipeline

- `seed_data.py` - generates a daily batch of fake transactions (Faker), deliberately including one record with a missing transaction_id and one with a negative amount, uploaded as CSV to `finance-data-landing/raw/<date>/`.
- `quality_gate.py` - reads the raw CSV via Spark's S3A connector, validates primary-key presence/uniqueness (via a Window + row_number() dedup check) and amount > 0. Valid rows go to `clean/<date>/`; invalid rows go to `_quarantine/<date>/` - quarantined rather than dropped, so nothing is silently lost - plus a printed summary of what was quarantined and why.
- `transform.py` - reads `clean/<date>/`, aggregates total spend and transaction count grouped by category, writes  partitioned Parquet (date=<date>/) to `finance-data-curated/`.
- `orchestrator.py` - a sequential Python runner chaining all three stages via subprocess, fail-fast (a failed stage stops the pipeline rather than letting a downstream stage run on bad/missing input).

## Trade-offs and assumptions

- **LocalStack over real AWS** :Chosen for reproducibility (no cloud credentials needed to run this repo), zero cost/billing risk, and because the brief explicitly asks for a one-command startup - trivial with LocalStack, awkward with real cloud credentials in someone else's hands. The same Terraform would deploy to real AWS by removing the endpoints block in providers.tf; nothing else would need to change.

- **IAM is provisioned but not locally enforced** : LocalStack Community accepts and stores IAM roles/policies correctly, but does not enforce permission boundaries at the API-call level - that's a LocalStack Pro feature. `finance_analyst's` policy is written as genuinely least-privilege (explicit read-only allowlist + explicit deny on writes), and would be enforced against real AWS, but that enforcement can't be demonstrated locally without a paid LocalStack tier.

- **A plain Python runner over Airflow/Prefect/Dagster**. For a 3-stage pipeline at this scale, a sequential runner gives ordered execution, per-stage logging, and fail-fast error handling - the properties that actually matter here - without the operational overhead of a scheduler/webserver/metadata DB for a take-home. This is a scale trade-off, not a skill gap: at production volume, with real scheduling, retries, and backfill needs, Airflow/Dagster would be the right call.

- **PySpark over DuckDB.** : For 50 rows, DuckDB would run circles around this in both dev speed and runtime. PySpark was chosen deliberately as the stronger signal for a data-engineer role expecting eventual real scale.

## Windows-specific friction

- PySpark's driver requires spark.driver.host / spark.driver.bindAddress pinned to 127.0.0.1 - without this, Spark's internal BlockManager RPC fails to register on Windows
- The bundled AWS CLI v2 on Windows has an unrelated bug (`RuntimeError: Could not determine home directory`) when invoked directly; verification during development used boto3 directly instead of `awslocal/aws` CLI for this reason.
- `Makefile` targets use Windows-compatible shell commands (timeout instead of sleep)

**Quarantine, not silent drop**. The brief allows "quarantined or logged" - this implementation does both: bad records are written to an inspectable _quarantine/ prefix and a summary is printed at run time, so a bad batch is both recoverable and immediately visible.


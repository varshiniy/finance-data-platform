
import subprocess
import sys
import time

STAGES = [
    ("seed_data.py", "Seeding raw transactions into landing"),
    ("quality_gate.py", "Validating and quarantining bad records"),
    ("transform.py", "Aggregating clean data into curated Parquet"),
]


def run_stage(script_name, description):
    print(f"\n{'=' * 60}")
    print(f"STAGE: {script_name}")
    print(f"{description}")
    print(f"{'=' * 60}")

    start = time.time()
    result = subprocess.run([sys.executable, script_name])
    elapsed = time.time() - start

    if result.returncode != 0:
        print(f"\n[FAILED] {script_name} exited with code {result.returncode} "
              f"after {elapsed:.1f}s")
        return False

    print(f"\n[OK] {script_name} completed in {elapsed:.1f}s")
    return True


def main():
    print("Finance Data Pipeline - starting run")
    overall_start = time.time()

    for script_name, description in STAGES:
        success = run_stage(script_name, description)
        if not success:
            print(f"\nPipeline stopped: {script_name} failed. "
                  f"Downstream stages were not run to avoid processing on "
                  f"top of a failure.")
            sys.exit(1)

    total_elapsed = time.time() - overall_start
    print(f"\n{'=' * 60}")
    print(f"Pipeline completed successfully in {total_elapsed:.1f}s")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
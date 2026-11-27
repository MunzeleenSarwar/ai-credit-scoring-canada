"""Run the full pipeline end to end, from raw downloads to the report.
Usage: python3 scripts/run_all.py
"""
import subprocess, sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = ["download_data.py", "clean_and_analyse_real.py", "sourced_aggregates.py",
         "simulation.py", "charts.py", "build_workbook.py", "build_report.py"]
for step in STEPS:
    print(f"\n===== {step} =====")
    r = subprocess.run([sys.executable, os.path.join(HERE, step)])
    if r.returncode != 0:
        print(f"FAILED at {step}")
        sys.exit(1)
print("\nPipeline complete.")

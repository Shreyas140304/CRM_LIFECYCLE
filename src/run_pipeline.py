
import subprocess
import pandas as pd
import sys
import logging
from pathlib import Path
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent

# Create logs folder
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)

# Configure logging
logging.basicConfig(
    filename=LOG_DIR / "pipeline.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

def run_step(module_name):
    logging.info(f"Starting: {module_name}")

    subprocess.run(
        [sys.executable, "-m", module_name],
        cwd=BASE_DIR,
        check=True
    )

    logging.info(f"Completed: {module_name}")


def log_row_counts():
    data_dir = BASE_DIR / "data"

    files = [
        data_dir / "raw" / "leads.csv",
        data_dir / "processed" / "cleaned_leads.csv",
        data_dir / "processed" / "cleaned_activities.csv",
        data_dir / "processed" / "cleaned_opportunities.csv",
        data_dir / "processed" / "cleaned_orders.csv",
        data_dir / "processed" / "cleaned_tickets.csv",
        data_dir / "processed" / "classified_leads.csv",
    ]

    counts = {}

    for file in files:
        if not file.exists():
            raise FileNotFoundError(f"Missing file: {file}")

        count = len(pd.read_csv(file))
        counts[file.name] = count

        logging.info(f"{file.name}: {count} rows")

    # Bad-run check: every cleaned lead must be classified
    if counts["cleaned_leads.csv"] != counts["classified_leads.csv"]:
        raise ValueError("Lead count mismatch! Not all cleaned leads were classified.")

    logging.info("Row-count validation passed.")

def main():
    start_time = datetime.now()

    try:
        logging.info("========== PIPELINE STARTED ==========")

        run_step("src.cleaned")
        run_step("src.load_database")
        run_step("src.lead_scoring")
        log_row_counts()

        logging.info("========== PIPELINE SUCCESSFUL ==========")
        print("Pipeline completed successfully!")

    except subprocess.CalledProcessError as error:
        logging.exception(f"Pipeline failed at: {error.cmd}")
        print("Pipeline failed! Check logs/pipeline.log")

        sys.exit(1)

    finally:
        duration = datetime.now() - start_time
        logging.info(f"Total execution time: {duration}")


if __name__ == "__main__":
    main()

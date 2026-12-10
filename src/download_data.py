"""Download the Olist dataset from Kaggle into data/raw/.

Usage:
    python -m src.download_data

Requires a Kaggle account and configured credentials:
  - kaggle.json in ~/.kaggle/ (Kaggle > Settings > API > Create New Token), or
  - the KAGGLE_USERNAME and KAGGLE_KEY environment variables.
"""
import shutil
from pathlib import Path

import kagglehub

from src.config import DATA_RAW, RAW_FILES

DATASET = "olistbr/brazilian-ecommerce"


def main() -> None:
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    cache_dir = Path(kagglehub.dataset_download(DATASET))
    for name in RAW_FILES.values():
        src = cache_dir / name
        if not src.exists():
            print(f"Missing from download: {name}")
            continue
        shutil.copy2(src, DATA_RAW / name)
        print(f"OK  {name}")
    print(f"Data saved to {DATA_RAW}")


if __name__ == "__main__":
    main()

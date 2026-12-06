"""Descarga el dataset de Olist desde Kaggle a data/raw/.

Uso:
    python -m src.download_data

Requiere una cuenta de Kaggle y credenciales configuradas:
  - kaggle.json en ~/.kaggle/ (Kaggle > Settings > API > Create New Token), o
  - variables de entorno KAGGLE_USERNAME y KAGGLE_KEY.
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
            print(f"Falta en la descarga: {name}")
            continue
        shutil.copy2(src, DATA_RAW / name)
        print(f"OK  {name}")
    print(f"Datos en {DATA_RAW}")


if __name__ == "__main__":
    main()

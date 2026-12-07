"""Precompute heavy M4 retail analytics responses into the local JSON cache."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.database import SessionLocal, configure_database
from app.routers.retail_analytics import (
    basket_rules,
    demand_forecast,
    recommendation_eval,
    rfm_segmentation,
)


def main() -> None:
    parser = argparse.ArgumentParser(description="Precompute M4 retail analytics cache.")
    parser.add_argument("--database-url", default=None, help="Optional database URL override")
    parser.add_argument("--refresh", action="store_true", help="Force recompute even if cache matches")
    args = parser.parse_args()

    if args.database_url:
        configure_database(args.database_url)

    with SessionLocal() as db:
        rfm_segmentation(refresh=args.refresh, db=db)
        basket_rules(refresh=args.refresh, db=db)
        recommendation_eval(refresh=args.refresh, db=db)
        demand_forecast(refresh=args.refresh, db=db)
    print("Precomputed M4 retail analytics cache successfully.")


if __name__ == "__main__":
    main()

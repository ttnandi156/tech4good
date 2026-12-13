from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional

from backend.app.models import OpportunityCreate
from backend.app.storage import OpportunityRepository
from backend.scrapers.sources import SCRAPER_REGISTRY


def ingest_from_json(
    input_path: Path, repository: Optional[OpportunityRepository] = None
) -> dict[str, object]:
    """Load opportunities from a JSON file and upsert them with deduplication."""
    repo = repository or OpportunityRepository()
    raw = json.loads(input_path.read_text(encoding="utf-8"))
    items = [OpportunityCreate(**entry) for entry in raw]
    added, skipped = repo.bulk_upsert(items)
    meta = repo.get_filter_metadata()
    return {
        "source": str(input_path),
        "added": len(added),
        "skipped_duplicates": skipped,
        "total_stored": meta["total"],
        "added_ids": [item.id for item in added],
    }


def run_live_scrapers(
    source_keys: Optional[list[str]] = None,
    repository: Optional[OpportunityRepository] = None,
) -> dict[str, object]:
    """Run registered live scrapers and upsert any extracted opportunities."""
    repo = repository or OpportunityRepository()
    keys = source_keys or list(SCRAPER_REGISTRY.keys())
    collected: list[OpportunityCreate] = []
    errors: dict[str, str] = {}

    for key in keys:
        scraper_cls = SCRAPER_REGISTRY.get(key)
        if scraper_cls is None:
            errors[key] = f"Unknown scraper key: {key}"
            continue
        scraper = scraper_cls()
        try:
            collected.extend(scraper.scrape())
        except Exception as exc:  # noqa: BLE001 - continue across independent portals
            errors[key] = str(exc)

    added, skipped = repo.bulk_upsert(collected)
    meta = repo.get_filter_metadata()
    return {
        "scrapers_run": keys,
        "extracted": len(collected),
        "added": len(added),
        "skipped_duplicates": skipped,
        "total_stored": meta["total"],
        "errors": errors,
    }


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Ingest undergraduate research & fellowship opportunities."
    )
    parser.add_argument(
        "--input",
        type=Path,
        help="Path to a JSON list of opportunities to deduplicate and upload.",
    )
    parser.add_argument(
        "--live",
        action="store_true",
        help="Run registered live HTTP scrapers.",
    )
    parser.add_argument(
        "--source",
        action="append",
        dest="sources",
        help="Specific scraper key to run (repeatable).",
    )
    args = parser.parse_args()

    if args.input:
        summary = ingest_from_json(args.input)
        print(json.dumps(summary, indent=2))
        return

    if args.live:
        summary = run_live_scrapers(source_keys=args.sources)
        print(json.dumps(summary, indent=2))
        return

    repo = OpportunityRepository()
    print(json.dumps(repo.get_filter_metadata(), indent=2))


if __name__ == "__main__":
    main()

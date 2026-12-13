from __future__ import annotations

import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterator, Iterable, Optional
from urllib.parse import urlparse

from backend.app.models import Opportunity, OpportunityCreate

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_JSON_PATH = REPO_ROOT / "data" / "opportunities.json"
DEFAULT_DB_PATH = REPO_ROOT / "data" / "tech4good.db"


def normalize_text(value: str) -> str:
    """Lowercase and collapse punctuation/whitespace for deduplication keys."""
    cleaned = re.sub(r"[^a-z0-9\s]", " ", value.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def normalize_url(url: str) -> str:
    """Normalize URL scheme, host, and trailing slashes for comparison."""
    parsed = urlparse(url.strip())
    netloc = parsed.netloc.lower()
    if netloc.startswith("www."):
        netloc = netloc[4:]
    path = parsed.path.rstrip("/")
    query = f"?{parsed.query}" if parsed.query else ""
    return f"{netloc}{path}{query}"


def slugify_id(title: str, organization: str) -> str:
    """Generate a deterministic URL-safe ID from title and organization."""
    base = normalize_text(f"{organization} {title}")
    slug = re.sub(r"\s+", "-", base)[:80].strip("-")
    return slug or "opportunity"


def _utc_now_iso() -> str:
    return (
        datetime.now(timezone.utc)
        .replace(microsecond=0)
        .isoformat()
        .replace("+00:00", "Z")
    )


def _today_iso() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def _is_duplicate(candidate: OpportunityCreate | Opportunity, existing: Opportunity) -> bool:
    """Return True when candidate represents the same opportunity as existing."""
    cand_id = getattr(candidate, "id", None)
    if cand_id and cand_id == existing.id:
        return True

    cand_title = normalize_text(candidate.title)
    cand_org = normalize_text(candidate.organization)
    exist_title = normalize_text(existing.title)
    exist_org = normalize_text(existing.organization)

    if cand_title == exist_title and cand_org == exist_org:
        return True

    cand_url = normalize_url(candidate.url)
    exist_url = normalize_url(existing.url)
    if cand_url and cand_url == exist_url:
        if cand_title == exist_title or cand_title in exist_title or exist_title in cand_title:
            return True

    return False


class OpportunityRepository:
    """SQLite + JSON-backed store for curated and scraped opportunities."""

    def __init__(
        self,
        json_path: Path = DEFAULT_JSON_PATH,
        db_path: Path = DEFAULT_DB_PATH,
        sync_json: bool = True,
    ) -> None:
        self.json_path = Path(json_path)
        self.db_path = Path(db_path)
        self.sync_json = sync_json
        self._init_db()
        self._seed_from_json_if_empty()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS opportunities (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    organization TEXT NOT NULL,
                    deadline TEXT NOT NULL,
                    deadline_iso TEXT,
                    eligibility TEXT NOT NULL,
                    undergraduate_eligible INTEGER NOT NULL DEFAULT 1,
                    funding_summary TEXT NOT NULL,
                    description TEXT NOT NULL,
                    category TEXT NOT NULL,
                    disciplines_json TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    url TEXT NOT NULL,
                    last_verified TEXT,
                    created_at TEXT NOT NULL
                )
                """
            )
            conn.commit()

    def _row_to_model(self, row: sqlite3.Row) -> Opportunity:
        return Opportunity(
            id=row["id"],
            title=row["title"],
            organization=row["organization"],
            deadline=row["deadline"],
            deadline_iso=row["deadline_iso"],
            eligibility=row["eligibility"],
            undergraduate_eligible=bool(row["undergraduate_eligible"]),
            funding_summary=row["funding_summary"],
            description=row["description"],
            category=row["category"],
            disciplines=json.loads(row["disciplines_json"]),
            source_name=row["source_name"],
            url=row["url"],
            last_verified=row["last_verified"],
            created_at=row["created_at"],
        )

    def _insert_row(self, conn: sqlite3.Connection, item: Opportunity) -> None:
        conn.execute(
            """
            INSERT INTO opportunities (
                id, title, organization, deadline, deadline_iso,
                eligibility, undergraduate_eligible, funding_summary,
                description, category, disciplines_json, source_name,
                url, last_verified, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item.id,
                item.title,
                item.organization,
                item.deadline,
                item.deadline_iso,
                item.eligibility,
                1 if item.undergraduate_eligible else 0,
                item.funding_summary,
                item.description,
                item.category,
                json.dumps(item.disciplines),
                item.source_name,
                item.url,
                item.last_verified,
                item.created_at,
            ),
        )

    def _seed_from_json_if_empty(self) -> None:
        with self._connect() as conn:
            count = conn.execute("SELECT COUNT(*) FROM opportunities").fetchone()[0]
        if count > 0 or not self.json_path.exists():
            return

        raw = json.loads(self.json_path.read_text(encoding="utf-8"))
        items = [OpportunityCreate(**entry) for entry in raw]
        self.bulk_upsert(items, write_json=False)

    def _all_items(self) -> list[Opportunity]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM opportunities").fetchall()
        return [self._row_to_model(row) for row in rows]

    def _write_json_snapshot(self, items: list[Opportunity]) -> None:
        if not self.sync_json:
            return
        self.json_path.parent.mkdir(parents=True, exist_ok=True)
        payload = [item.model_dump() for item in items]
        self.json_path.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    def _make_unique_id(
        self, candidate: OpportunityCreate, existing_ids: set[str]
    ) -> str:
        base_id = candidate.id.strip() if candidate.id else slugify_id(
            candidate.title, candidate.organization
        )
        unique_id = base_id
        suffix = 2
        while unique_id in existing_ids:
            unique_id = f"{base_id}-{suffix}"
            suffix += 1
        return unique_id

    def add_opportunity(
        self, payload: OpportunityCreate, write_json: bool = True
    ) -> tuple[str, Opportunity]:
        """Insert a single opportunity if not a duplicate; return (status, record)."""
        existing = self._all_items()
        for item in existing:
            if _is_duplicate(payload, item):
                return "duplicate", item

        existing_ids = {item.id for item in existing}
        record = Opportunity(
            id=self._make_unique_id(payload, existing_ids),
            title=payload.title.strip(),
            organization=payload.organization.strip(),
            deadline=payload.deadline.strip(),
            deadline_iso=payload.deadline_iso,
            eligibility=payload.eligibility.strip(),
            undergraduate_eligible=payload.undergraduate_eligible,
            funding_summary=payload.funding_summary.strip(),
            description=payload.description.strip(),
            category=payload.category.strip(),
            disciplines=payload.disciplines,
            source_name=payload.source_name.strip(),
            url=payload.url.strip(),
            last_verified=payload.last_verified or _today_iso(),
            created_at=_utc_now_iso(),
        )
        with self._connect() as conn:
            self._insert_row(conn, record)
            conn.commit()

        if write_json:
            self._write_json_snapshot(existing + [record])
        return "created", record

    def bulk_upsert(
        self, payloads: Iterable[OpportunityCreate], write_json: bool = True
    ) -> tuple[list[Opportunity], int]:
        """Insert non-duplicate opportunities in a batch; return (added, skipped_count)."""
        existing = self._all_items()
        existing_ids = {item.id for item in existing}
        added: list[Opportunity] = []
        skipped = 0

        for payload in payloads:
            if any(_is_duplicate(payload, item) for item in existing):
                skipped += 1
                continue

            record_id = self._make_unique_id(payload, existing_ids)
            existing_ids.add(record_id)
            record = Opportunity(
                id=record_id,
                title=payload.title.strip(),
                organization=payload.organization.strip(),
                deadline=payload.deadline.strip(),
                deadline_iso=payload.deadline_iso,
                eligibility=payload.eligibility.strip(),
                undergraduate_eligible=payload.undergraduate_eligible,
                funding_summary=payload.funding_summary.strip(),
                description=payload.description.strip(),
                category=payload.category.strip(),
                disciplines=payload.disciplines,
                source_name=payload.source_name.strip(),
                url=payload.url.strip(),
                last_verified=payload.last_verified or _today_iso(),
                created_at=getattr(payload, "created_at", None) or _utc_now_iso(),
            )
            existing.append(record)
            added.append(record)

        if added:
            with self._connect() as conn:
                for record in added:
                    self._insert_row(conn, record)
                conn.commit()
            if write_json:
                self._write_json_snapshot(existing)

        return added, skipped

    def get_by_id(self, opportunity_id: str) -> Optional[Opportunity]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM opportunities WHERE id = ?", (opportunity_id,)
            ).fetchone()
        return self._row_to_model(row) if row else None

    def list_opportunities(
        self,
        q: Optional[str] = None,
        category: Optional[str] = None,
        source_name: Optional[str] = None,
        discipline: Optional[str] = None,
        undergraduate_only: bool = False,
        sort: str = "deadline",
        limit: int = 50,
        offset: int = 0,
    ) -> tuple[int, list[Opportunity]]:
        items = self._all_items()

        if undergraduate_only:
            items = [i for i in items if i.undergraduate_eligible]

        if category:
            target = category.strip().lower()
            items = [i for i in items if i.category.lower() == target]

        if source_name:
            target = source_name.strip().lower()
            items = [i for i in items if i.source_name.lower() == target]

        if discipline:
            target = discipline.strip().lower()
            items = [
                i
                for i in items
                if any(d.lower() == target for d in i.disciplines)
            ]

        if q:
            query = q.strip().lower()
            items = [
                i
                for i in items
                if query
                in " ".join(
                    [
                        i.title,
                        i.organization,
                        i.description,
                        i.eligibility,
                        i.funding_summary,
                        i.source_name,
                        i.category,
                        " ".join(i.disciplines),
                    ]
                ).lower()
            ]

        if sort == "title":
            items.sort(key=lambda i: i.title.lower())
        elif sort == "recent":
            items.sort(key=lambda i: i.created_at, reverse=True)
        else:
            items.sort(
                key=lambda i: (
                    i.deadline_iso is None,
                    i.deadline_iso or "9999-12-31",
                    i.title.lower(),
                )
            )

        total = len(items)
        return total, items[offset : offset + limit]

    def get_filter_metadata(self) -> dict[str, object]:
        items = self._all_items()
        categories = sorted({i.category for i in items})
        sources = sorted({i.source_name for i in items})
        disciplines = sorted({d for i in items for d in i.disciplines})
        return {
            "total": len(items),
            "categories": categories,
            "sources": sources,
            "disciplines": disciplines,
        }

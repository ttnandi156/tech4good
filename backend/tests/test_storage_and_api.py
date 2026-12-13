from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from typing import Any, Optional

import anyio

from backend.app.main import create_app
from backend.app.models import Opportunity, OpportunityCreate
from backend.app.storage import (
    DEFAULT_JSON_PATH,
    OpportunityRepository,
    normalize_text,
)


def call_asgi(
    app: Any,
    method: str,
    path: str,
    query_string: str = "",
    body: Optional[dict[str, Any]] = None,
) -> tuple[int, dict[str, Any]]:
    """Invoke a FastAPI ASGI app in-memory without external HTTP dependencies."""
    payload_bytes = json.dumps(body).encode("utf-8") if body is not None else b""
    headers = [(b"host", b"testserver")]
    if body is not None:
        headers.append((b"content-type", b"application/json"))
        headers.append((b"content-length", str(len(payload_bytes)).encode("ascii")))

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "http",
        "path": path,
        "raw_path": path.encode("ascii"),
        "query_string": query_string.encode("ascii"),
        "headers": headers,
        "client": ("127.0.0.1", 50000),
        "server": ("testserver", 80),
    }

    sent_body = False
    status_code = 500
    response_chunks: list[bytes] = []

    async def receive() -> dict[str, Any]:
        nonlocal sent_body
        if not sent_body:
            sent_body = True
            return {"type": "http.request", "body": payload_bytes, "more_body": False}
        return {"type": "http.disconnect"}

    async def send(message: dict[str, Any]) -> None:
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = message["status"]
        elif message["type"] == "http.response.body":
            response_chunks.append(message.get("body", b""))

    anyio.run(app, scope, receive, send)
    raw_body = b"".join(response_chunks).decode("utf-8")
    return status_code, json.loads(raw_body) if raw_body else {}


class TestOpportunitiesDatasetAndApi(unittest.TestCase):
    def test_seed_json_valid_and_deduplicated(self) -> None:
        self.assertTrue(DEFAULT_JSON_PATH.exists(), "data/opportunities.json must exist")
        raw = json.loads(DEFAULT_JSON_PATH.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(raw), 15)

        seen_pairs: set[tuple[str, str]] = set()
        for entry in raw:
            opp = Opportunity(**entry)
            self.assertTrue(opp.undergraduate_eligible)
            pair = (normalize_text(opp.title), normalize_text(opp.organization))
            self.assertNotIn(pair, seen_pairs, f"Duplicate seed entry: {pair}")
            seen_pairs.add(pair)

    def test_repository_deduplication_and_shared_portal_urls(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            json_path = tmp / "opportunities.json"
            db_path = tmp / "test.db"
            json_path.write_text("[]", encoding="utf-8")

            repo = OpportunityRepository(
                json_path=json_path, db_path=db_path, sync_json=True
            )

            first = OpportunityCreate(
                title="NIH Summer Internship Program (SIP)",
                organization="National Institutes of Health (NIH OITE)",
                deadline="Winter 2027",
                eligibility="Undergraduate U.S. citizens or permanent residents.",
                funding_summary="Paid summer biomedical research stipend.",
                description="Full-time summer biomedical research at NIH.",
                category="Summer Research",
                disciplines=["Biology", "Biomedical Sciences"],
                source_name="NIH OITE",
                url="https://www.training.nih.gov",
            )
            distinct_same_portal = OpportunityCreate(
                title="NIH Undergraduate Scholarship Program (UGSP)",
                organization="National Institutes of Health (NIH OITE)",
                deadline="Winter 2027",
                eligibility="Undergraduates from disadvantaged backgrounds with financial need.",
                funding_summary="Up to $20,000 per year plus paid summer research.",
                description="Scholarship and research training at NIH.",
                category="Scholarship",
                disciplines=["Biomedical Sciences"],
                source_name="NIH OITE",
                url="https://www.training.nih.gov/",
            )
            duplicate_of_first = OpportunityCreate(
                title="NIH Summer Internship Program (SIP)",
                organization="National Institutes of Health NIH OITE",
                deadline="Winter 2027",
                eligibility="Undergraduate U.S. citizens or permanent residents.",
                funding_summary="Paid summer biomedical research stipend.",
                description="Duplicate entry with slight punctuation difference.",
                category="Summer Research",
                disciplines=["Biology"],
                source_name="NIH OITE",
                url="http://training.nih.gov/",
            )

            s1, r1 = repo.add_opportunity(first)
            s2, r2 = repo.add_opportunity(distinct_same_portal)
            s3, r3 = repo.add_opportunity(duplicate_of_first)

            self.assertEqual(s1, "created")
            self.assertEqual(s2, "created")
            self.assertEqual(s3, "duplicate")
            self.assertEqual(r3.id, r1.id)
            self.assertNotEqual(r1.id, r2.id)

            saved_json = json.loads(json_path.read_text(encoding="utf-8"))
            self.assertEqual(len(saved_json), 2)

    def test_fastapi_endpoints_end_to_end(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            json_path = tmp / "opportunities.json"
            db_path = tmp / "api.db"
            json_path.write_text(
                DEFAULT_JSON_PATH.read_text(encoding="utf-8"), encoding="utf-8"
            )
            repo = OpportunityRepository(
                json_path=json_path, db_path=db_path, sync_json=True
            )
            app = create_app(repository=repo)

            code, root_data = call_asgi(app, "GET", "/")
            self.assertEqual(code, 200)
            self.assertEqual(root_data["status"], "ok")
            self.assertGreaterEqual(root_data["total_opportunities"], 15)

            code, health_data = call_asgi(app, "GET", "/health")
            self.assertEqual(code, 200)
            self.assertEqual(health_data["status"], "healthy")

            code, filtered = call_asgi(
                app, "GET", "/opportunities", query_string="q=SULI&category=National%20Lab%20Internship"
            )
            self.assertEqual(code, 200)
            self.assertEqual(filtered["total"], 1)
            self.assertIn("SULI", filtered["items"][0]["title"])

            code, filters_meta = call_asgi(app, "GET", "/opportunities/filters")
            self.assertEqual(code, 200)
            self.assertIn("Scholarship", filters_meta["categories"])
            self.assertIn("NIH OITE", filters_meta["sources"])

            code, missing = call_asgi(app, "GET", "/opportunities/does-not-exist")
            self.assertEqual(code, 404)
            self.assertIn("not found", missing["detail"])

            new_payload = {
                "title": "Woods Hole Oceanographic Institution Summer Student Fellowship",
                "organization": "Woods Hole Oceanographic Institution (WHOI)",
                "deadline": "February 5, 2027",
                "deadline_iso": "2027-02-05",
                "eligibility": "Undergraduate juniors and seniors in science or engineering.",
                "undergraduate_eligible": True,
                "funding_summary": "Weekly summer stipend plus travel and housing allowance.",
                "description": "10-to-12 week independent ocean science and engineering summer research fellowship.",
                "category": "Fellowship",
                "disciplines": ["Oceanography", "Engineering"],
                "source_name": "WHOI",
                "url": "https://www.whoi.edu/what-we-do/educate/undergraduate-programs/",
            }
            code, created = call_asgi(app, "POST", "/opportunities", body=new_payload)
            self.assertEqual(code, 201)
            self.assertEqual(created["status"], "created")

            code, dup = call_asgi(app, "POST", "/opportunities", body=new_payload)
            self.assertEqual(code, 201)
            self.assertEqual(dup["status"], "duplicate")

            code, bulk_res = call_asgi(
                app,
                "POST",
                "/opportunities/bulk",
                body={
                    "items": [
                        new_payload,
                        {
                            **new_payload,
                            "title": "MIT Summer Research Program (MSRP)",
                            "organization": "Massachusetts Institute of Technology",
                            "url": "https://oge.mit.edu/msrp/",
                        },
                    ]
                },
            )
            self.assertEqual(code, 200)
            self.assertEqual(bulk_res["added"], 1)
            self.assertEqual(bulk_res["skipped_duplicates"], 1)


if __name__ == "__main__":
    unittest.main()

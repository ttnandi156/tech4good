from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from backend.app.storage import OpportunityRepository
from backend.scrapers.ingest import ingest_from_json
from backend.scrapers.sources import (
    NihOiteScraper,
    NsfReuSiteScraper,
    PathwaysToScienceScraper,
)


class TestScrapersAndIngest(unittest.TestCase):
    def test_nsf_reu_parser(self) -> None:
        html = """
        <html><body>
          <table><tbody>
            <tr>
              <td class="title"><a href="/reu/site-123">Distributed Systems REU Site</a></td>
              <td class="institution">State University</td>
              <td class="deadline">February 15, 2027</td>
              <td class="funding">$7,000 stipend + housing</td>
              <td class="discipline">Computer Science, Engineering</td>
              <td class="description">10-week summer research in distributed computing.</td>
            </tr>
          </tbody></table>
        </body></html>
        """
        scraper = NsfReuSiteScraper()
        items = scraper.parse_html(html, source_url="https://www.nsf.gov/crssprgm/reu/")
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].title, "Distributed Systems REU Site")
        self.assertEqual(items[0].organization, "State University")
        self.assertEqual(items[0].url, "https://www.nsf.gov/reu/site-123")
        self.assertEqual(items[0].disciplines, ["Computer Science", "Engineering"])

    def test_pathways_and_nih_parsers(self) -> None:
        pathways_html = """
        <div class="program-listing">
          <h3 class="program-title"><a href="program.aspx?id=42">Marine Ecology Summer REU</a></h3>
          <div class="institution">Coastal Marine Lab</div>
          <div class="deadline">February 1, 2027</div>
          <div class="eligibility">Rising sophomores, juniors, and seniors.</div>
          <div class="stipend">$6,500 stipend and housing</div>
          <p class="description">Field and lab research in coastal ecology.</p>
        </div>
        """
        nih_html = """
        <article class="program-card">
          <h3><a href="/programs/sip">Summer Internship Program (SIP)</a></h3>
          <div class="deadline">February 2027</div>
          <div class="eligibility">Undergraduate U.S. citizens and permanent residents.</div>
          <div class="funding">Paid monthly stipend</div>
          <p class="description">Hands-on biomedical research in NIH intramural labs.</p>
        </article>
        """
        p_items = PathwaysToScienceScraper().parse_html(pathways_html)
        n_items = NihOiteScraper().parse_html(nih_html)
        self.assertEqual(len(p_items), 1)
        self.assertEqual(p_items[0].source_name, "Pathways to Science")
        self.assertEqual(len(n_items), 1)
        self.assertEqual(n_items[0].url, "https://www.training.nih.gov/programs/sip")

    def test_ingest_from_json_deduplicates(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            store_json = tmp / "store.json"
            store_json.write_text("[]", encoding="utf-8")
            batch_json = tmp / "batch.json"
            batch_json.write_text(
                json.dumps(
                    [
                        {
                            "title": "Example Undergraduate Grant",
                            "organization": "Example Foundation",
                            "deadline": "March 1, 2027",
                            "eligibility": "Full-time undergraduates.",
                            "funding_summary": "$5,000 research grant",
                            "description": "Supports independent undergraduate research projects.",
                            "category": "Scholarship",
                            "disciplines": ["STEM"],
                            "source_name": "Example Portal",
                            "url": "https://example.org/grant",
                        }
                    ]
                ),
                encoding="utf-8",
            )
            repo = OpportunityRepository(
                json_path=store_json, db_path=tmp / "db.sqlite3", sync_json=True
            )
            first = ingest_from_json(batch_json, repository=repo)
            second = ingest_from_json(batch_json, repository=repo)
            self.assertEqual(first["added"], 1)
            self.assertEqual(second["added"], 0)
            self.assertEqual(second["skipped_duplicates"], 1)


if __name__ == "__main__":
    unittest.main()

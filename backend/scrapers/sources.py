from __future__ import annotations

from typing import Optional

from backend.app.models import OpportunityCreate
from backend.scrapers.base import BaseScraper, clean_whitespace, resolve_url


class NsfReuSiteScraper(BaseScraper):
    """Parses NSF REU / ETAP site directory HTML listings."""

    source_name = "NSF REU / ETAP"
    default_url = "https://www.nsf.gov/crssprgm/reu/reu_search.jsp"

    def parse_html(
        self, html: str, source_url: Optional[str] = None
    ) -> list[OpportunityCreate]:
        base = source_url or self.default_url
        soup = self.make_soup(html)
        results: list[OpportunityCreate] = []

        # Supports both table-based REU listings and card-based ETAP entries.
        rows = soup.select("table tbody tr, .reu-site-card, article.opportunity")
        for row in rows:
            link = row.select_one("a[href]")
            title_el = row.select_one("h2, h3, .site-title, td.title") or link
            title = clean_whitespace(title_el.get_text() if title_el else "")
            if len(title) < 3:
                continue

            org_el = row.select_one(".institution, .organization, td.institution")
            organization = (
                clean_whitespace(org_el.get_text())
                if org_el
                else "National Science Foundation (REU Host)"
            )

            deadline_el = row.select_one(".deadline, td.deadline")
            deadline = (
                clean_whitespace(deadline_el.get_text())
                if deadline_el
                else "January - March (varies by host site)"
            )

            funding_el = row.select_one(".stipend, .funding, td.funding")
            funding = (
                clean_whitespace(funding_el.get_text())
                if funding_el
                else "Standard NSF REU stipend (~$600-$700/week) plus housing/travel support."
            )

            desc_el = row.select_one(".description, p, td.description")
            description = (
                clean_whitespace(desc_el.get_text())
                if desc_el
                else f"NSF-funded undergraduate summer research experience: {title}."
            )
            if len(description) < 10:
                description = f"NSF-funded undergraduate summer research experience: {title}."

            disciplines_el = row.select_one(".discipline, .disciplines, td.discipline")
            disciplines = (
                [
                    d.strip()
                    for d in clean_whitespace(disciplines_el.get_text()).split(",")
                    if d.strip()
                ]
                if disciplines_el
                else ["STEM"]
            )

            href = link.get("href") if link else None
            results.append(
                OpportunityCreate(
                    title=title,
                    organization=organization,
                    deadline=deadline,
                    eligibility=(
                        "Undergraduate students (U.S. citizens, nationals, or permanent "
                        "residents) returning to an undergraduate degree program."
                    ),
                    undergraduate_eligible=True,
                    funding_summary=funding,
                    description=description,
                    category="Summer Research",
                    disciplines=disciplines,
                    source_name=self.source_name,
                    url=resolve_url(base, href),
                    last_verified=self.today_iso(),
                )
            )
        return results


class PathwaysToScienceScraper(BaseScraper):
    """Parses Pathways to Science undergraduate summer research listings."""

    source_name = "Pathways to Science"
    default_url = "https://www.pathwaystoscience.org/Undergrads.aspx"

    def parse_html(
        self, html: str, source_url: Optional[str] = None
    ) -> list[OpportunityCreate]:
        base = source_url or self.default_url
        soup = self.make_soup(html)
        results: list[OpportunityCreate] = []

        cards = soup.select(".program-listing, .opportunity-item, article.program")
        for card in cards:
            link = card.select_one("a[href]")
            title_el = card.select_one("h2, h3, .program-title") or link
            title = clean_whitespace(title_el.get_text() if title_el else "")
            if len(title) < 3:
                continue

            org_el = card.select_one(".institution, .host-org")
            organization = (
                clean_whitespace(org_el.get_text())
                if org_el
                else "Pathways to Science Partner Institution"
            )

            deadline_el = card.select_one(".deadline")
            deadline = (
                clean_whitespace(deadline_el.get_text())
                if deadline_el
                else "January - February (annual summer cycle)"
            )

            elig_el = card.select_one(".eligibility")
            eligibility = (
                clean_whitespace(elig_el.get_text())
                if elig_el
                else "Undergraduate students enrolled in STEM or related degree programs."
            )

            funding_el = card.select_one(".funding, .stipend")
            funding = (
                clean_whitespace(funding_el.get_text())
                if funding_el
                else "Funded summer research stipend; check host listing for housing and travel."
            )

            desc_el = card.select_one(".description, p")
            description = (
                clean_whitespace(desc_el.get_text())
                if desc_el
                else f"Undergraduate research opportunity listed on Pathways to Science: {title}."
            )
            if len(description) < 10:
                description = f"Undergraduate research opportunity listed on Pathways to Science: {title}."

            href = link.get("href") if link else None
            results.append(
                OpportunityCreate(
                    title=title,
                    organization=organization,
                    deadline=deadline,
                    eligibility=eligibility,
                    undergraduate_eligible=True,
                    funding_summary=funding,
                    description=description,
                    category="Summer Research",
                    disciplines=["STEM"],
                    source_name=self.source_name,
                    url=resolve_url(base, href),
                    last_verified=self.today_iso(),
                )
            )
        return results


class NihOiteScraper(BaseScraper):
    """Parses NIH Office of Intramural Training & Education program pages."""

    source_name = "NIH OITE"
    default_url = "https://www.training.nih.gov"

    def parse_html(
        self, html: str, source_url: Optional[str] = None
    ) -> list[OpportunityCreate]:
        base = source_url or self.default_url
        soup = self.make_soup(html)
        results: list[OpportunityCreate] = []

        blocks = soup.select(".oite-program, .training-program, article.program-card")
        for block in blocks:
            link = block.select_one("a[href]")
            title_el = block.select_one("h2, h3, .program-name") or link
            title = clean_whitespace(title_el.get_text() if title_el else "")
            if len(title) < 3:
                continue

            deadline_el = block.select_one(".deadline")
            deadline = (
                clean_whitespace(deadline_el.get_text())
                if deadline_el
                else "Winter (typically January - February)"
            )

            elig_el = block.select_one(".eligibility")
            eligibility = (
                clean_whitespace(elig_el.get_text())
                if elig_el
                else "Undergraduate U.S. citizens or permanent residents in biomedical/health fields."
            )

            funding_el = block.select_one(".funding, .stipend")
            funding = (
                clean_whitespace(funding_el.get_text())
                if funding_el
                else "Paid NIH intramural research stipend or scholarship support."
            )

            desc_el = block.select_one(".description, p")
            description = (
                clean_whitespace(desc_el.get_text())
                if desc_el
                else f"NIH OITE intramural research training program: {title}."
            )
            if len(description) < 10:
                description = f"NIH OITE intramural research training program: {title}."

            href = link.get("href") if link else None
            results.append(
                OpportunityCreate(
                    title=title,
                    organization="National Institutes of Health (NIH OITE)",
                    deadline=deadline,
                    eligibility=eligibility,
                    undergraduate_eligible=True,
                    funding_summary=funding,
                    description=description,
                    category="Fellowship",
                    disciplines=["Biomedical Sciences", "Health Research"],
                    source_name=self.source_name,
                    url=resolve_url(base, href),
                    last_verified=self.today_iso(),
                )
            )
        return results


SCRAPER_REGISTRY: dict[str, type[BaseScraper]] = {
    "nsf-reu": NsfReuSiteScraper,
    "pathways": PathwaysToScienceScraper,
    "nih-oite": NihOiteScraper,
}

import OpportunityExplorer from "@/components/OpportunityExplorer";
import { fetchFilterMetadata, fetchOpportunities } from "@/lib/api";
import type { FilterMetadataResponse, Opportunity } from "@/lib/types";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  let initialOpportunities: Opportunity[] = [];
  let initialFilters: FilterMetadataResponse = {
    total: 0,
    categories: [],
    sources: [],
    disciplines: [],
  };
  let initialError: string | null = null;

  try {
    const [listRes, filterRes] = await Promise.all([
      fetchOpportunities({ undergraduate_only: true, limit: 100 }),
      fetchFilterMetadata(),
    ]);
    initialOpportunities = listRes.items;
    initialFilters = filterRes;
  } catch (err) {
    initialError =
      err instanceof Error ? err.message : "Unable to reach backend API";
  }

  return (
    <div>
      <div className="hero">
        <h1>Undergraduate Research, Grants &amp; Fellowships</h1>
        <p>
          Discover verified summer research programs, national laboratory
          internships, and merit fellowships curated from public sources
          including NSF REU, NIH OITE, DOE SULI, NASA OSTEM, and Pathways to
          Science.
        </p>
      </div>
      <OpportunityExplorer
        initialOpportunities={initialOpportunities}
        initialFilters={initialFilters}
        initialError={initialError}
      />
    </div>
  );
}

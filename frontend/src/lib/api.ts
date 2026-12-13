import type {
  FilterMetadataResponse,
  OpportunityCreatePayload,
  OpportunityListResponse,
} from "./types";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") ||
  "http://127.0.0.1:8000";

export interface OpportunityQueryParams {
  q?: string;
  category?: string;
  source_name?: string;
  discipline?: string;
  undergraduate_only?: boolean;
  sort?: "deadline" | "title" | "recent";
  limit?: number;
  offset?: number;
}

export async function fetchOpportunities(
  params: OpportunityQueryParams = {},
): Promise<OpportunityListResponse> {
  const search = new URLSearchParams();
  if (params.q) search.set("q", params.q);
  if (params.category) search.set("category", params.category);
  if (params.source_name) search.set("source_name", params.source_name);
  if (params.discipline) search.set("discipline", params.discipline);
  if (params.undergraduate_only) search.set("undergraduate_only", "true");
  if (params.sort) search.set("sort", params.sort);
  if (params.limit) search.set("limit", String(params.limit));
  if (params.offset) search.set("offset", String(params.offset));

  const queryString = search.toString();
  const url = `${API_BASE_URL}/opportunities${queryString ? `?${queryString}` : ""}`;
  const response = await fetch(url, { cache: "no-store" });
  if (!response.ok) {
    throw new Error(`Failed to fetch opportunities (${response.status})`);
  }
  return response.json();
}

export async function fetchFilterMetadata(): Promise<FilterMetadataResponse> {
  const response = await fetch(`${API_BASE_URL}/opportunities/filters`, {
    cache: "no-store",
  });
  if (!response.ok) {
    throw new Error(`Failed to fetch filters (${response.status})`);
  }
  return response.json();
}

export async function createOpportunity(
  payload: OpportunityCreatePayload,
): Promise<{ status: string; opportunity: { id: string; title: string } }> {
  const response = await fetch(`${API_BASE_URL}/opportunities`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    const detail = await response.text();
    throw new Error(`Failed to submit opportunity (${response.status}): ${detail}`);
  }
  return response.json();
}

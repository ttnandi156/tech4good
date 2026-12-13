export interface Opportunity {
  id: string;
  title: string;
  organization: string;
  deadline: string;
  deadline_iso: string | null;
  eligibility: string;
  undergraduate_eligible: boolean;
  funding_summary: string;
  description: string;
  category: string;
  disciplines: string[];
  source_name: string;
  url: string;
  last_verified: string | null;
  created_at: string;
}

export interface OpportunityListResponse {
  total: number;
  limit: number;
  offset: number;
  items: Opportunity[];
}

export interface FilterMetadataResponse {
  total: number;
  categories: string[];
  sources: string[];
  disciplines: string[];
}

export interface OpportunityCreatePayload {
  title: string;
  organization: string;
  deadline: string;
  deadline_iso?: string | null;
  eligibility: string;
  undergraduate_eligible: boolean;
  funding_summary: string;
  description: string;
  category: string;
  disciplines: string[];
  source_name: string;
  url: string;
}

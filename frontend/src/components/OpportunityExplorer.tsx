"use client";

import { useEffect, useState } from "react";
import { fetchFilterMetadata, fetchOpportunities } from "@/lib/api";
import type { FilterMetadataResponse, Opportunity } from "@/lib/types";

interface Props {
  initialOpportunities: Opportunity[];
  initialFilters: FilterMetadataResponse;
  initialError?: string | null;
}

export default function OpportunityExplorer({
  initialOpportunities,
  initialFilters,
  initialError = null,
}: Props) {
  const [opportunities, setOpportunities] =
    useState<Opportunity[]>(initialOpportunities);
  const [filters] = useState<FilterMetadataResponse>(initialFilters);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const [sourceName, setSourceName] = useState("");
  const [discipline, setDiscipline] = useState("");
  const [undergradOnly, setUndergradOnly] = useState(true);
  const [sort, setSort] = useState<"deadline" | "title" | "recent">("deadline");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(initialError);

  useEffect(() => {
    let active = true;
    async function load() {
      setLoading(true);
      setError(null);
      try {
        const res = await fetchOpportunities({
          q: query || undefined,
          category: category || undefined,
          source_name: sourceName || undefined,
          discipline: discipline || undefined,
          undergraduate_only: undergradOnly,
          sort,
          limit: 100,
        });
        if (active) {
          setOpportunities(res.items);
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Could not load opportunities from the backend API.",
          );
        }
      } finally {
        if (active) setLoading(false);
      }
    }

    const timer = setTimeout(load, 150);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [query, category, sourceName, discipline, undergradOnly, sort]);

  return (
    <section>
      <div className="filters-panel">
        <div className="field">
          <label htmlFor="search-q">Search</label>
          <input
            id="search-q"
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Keyword, stipend, NSF, NIH..."
          />
        </div>

        <div className="field">
          <label htmlFor="filter-category">Category</label>
          <select
            id="filter-category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            <option value="">All categories</option>
            {filters.categories.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-source">Source</label>
          <select
            id="filter-source"
            value={sourceName}
            onChange={(e) => setSourceName(e.target.value)}
          >
            <option value="">All sources</option>
            {filters.sources.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-discipline">Discipline</label>
          <select
            id="filter-discipline"
            value={discipline}
            onChange={(e) => setDiscipline(e.target.value)}
          >
            <option value="">All disciplines</option>
            {filters.disciplines.map((item) => (
              <option key={item} value={item}>
                {item}
              </option>
            ))}
          </select>
        </div>

        <div className="field">
          <label htmlFor="filter-sort">Sort by</label>
          <select
            id="filter-sort"
            value={sort}
            onChange={(e) =>
              setSort(e.target.value as "deadline" | "title" | "recent")
            }
          >
            <option value="deadline">Upcoming deadline</option>
            <option value="title">Title (A-Z)</option>
            <option value="recent">Recently added</option>
          </select>
        </div>

        <label className="checkbox-field">
          <input
            type="checkbox"
            checked={undergradOnly}
            onChange={(e) => setUndergradOnly(e.target.checked)}
          />
          Undergraduate eligible only
        </label>
      </div>

      {error && (
        <div className="status-banner" role="alert">
          <strong>Backend connection note:</strong> {error}. Make sure FastAPI
          is running on port 8000.
        </div>
      )}

      <p style={{ color: "var(--muted)", marginBottom: "1rem" }}>
        {loading
          ? "Updating results..."
          : `Showing ${opportunities.length} opportunities`}
      </p>

      <div className="grid">
        {opportunities.map((item) => (
          <article key={item.id} className="card">
            <div className="card-header">
              <div>
                <h2>{item.title}</h2>
                <div className="org">{item.organization}</div>
              </div>
              <span className="badge">{item.category}</span>
            </div>

            <p style={{ margin: 0, fontSize: "0.92rem" }}>{item.description}</p>

            <div className="meta-row">
              <span className="meta-label">Deadline: </span>
              <span className="badge badge-warn">{item.deadline}</span>
            </div>

            <div className="meta-row">
              <span className="meta-label">Funding: </span>
              {item.funding_summary}
            </div>

            <div className="meta-row">
              <span className="meta-label">Eligibility: </span>
              {item.eligibility}
            </div>

            {item.disciplines.length > 0 && (
              <div className="tags">
                {item.disciplines.map((disc) => (
                  <span key={disc} className="tag">
                    {disc}
                  </span>
                ))}
              </div>
            )}

            <div className="card-footer">
              <span>Source: {item.source_name}</span>
              <a
                href={item.url}
                target="_blank"
                rel="noopener noreferrer"
                className="btn"
              >
                Visit Portal
              </a>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}

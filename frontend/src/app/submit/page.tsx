"use client";

import { FormEvent, useState } from "react";
import { createOpportunity } from "@/lib/api";

export default function SubmitOpportunityPage() {
  const [title, setTitle] = useState("");
  const [organization, setOrganization] = useState("");
  const [deadline, setDeadline] = useState("");
  const [deadlineIso, setDeadlineIso] = useState("");
  const [eligibility, setEligibility] = useState("");
  const [fundingSummary, setFundingSummary] = useState("");
  const [description, setDescription] = useState("");
  const [category, setCategory] = useState("Summer Research");
  const [disciplinesText, setDisciplinesText] = useState("STEM");
  const [sourceName, setSourceName] = useState("");
  const [url, setUrl] = useState("");
  const [undergraduateEligible, setUndergraduateEligible] = useState(true);
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setStatusMessage(null);

    try {
      const disciplines = disciplinesText
        .split(",")
        .map((item) => item.trim())
        .filter(Boolean);
      const res = await createOpportunity({
        title,
        organization,
        deadline,
        deadline_iso: deadlineIso || null,
        eligibility,
        undergraduate_eligible: undergraduateEligible,
        funding_summary: fundingSummary,
        description,
        category,
        disciplines,
        source_name: sourceName,
        url,
      });

      if (res.status === "duplicate") {
        setStatusMessage(
          `Already listed (deduplicated): "${res.opportunity.title}".`,
        );
      } else {
        setStatusMessage(
          `Successfully added "${res.opportunity.title}" (ID: ${res.opportunity.id}).`,
        );
        setTitle("");
        setOrganization("");
        setDeadline("");
        setDeadlineIso("");
        setEligibility("");
        setFundingSummary("");
        setDescription("");
        setSourceName("");
        setUrl("");
      }
    } catch (err) {
      setStatusMessage(
        err instanceof Error ? err.message : "Failed to submit opportunity.",
      );
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <section style={{ maxWidth: "720px" }}>
      <div className="hero">
        <h1>Submit an Opportunity</h1>
        <p>
          Add a publicly available undergraduate research program, grant, or
          fellowship. Submissions are automatically deduplicated before saving.
        </p>
      </div>

      {statusMessage && (
        <div className="status-banner" role="status">
          {statusMessage}
        </div>
      )}

      <form
        onSubmit={handleSubmit}
        className="card"
        style={{ gap: "1rem" }}
      >
        <div className="field">
          <label htmlFor="opp-title">Program Title *</label>
          <input
            id="opp-title"
            required
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="e.g., NSF REU Site in Computational Biology"
          />
        </div>

        <div className="field">
          <label htmlFor="opp-org">Organization / Institution *</label>
          <input
            id="opp-org"
            required
            value={organization}
            onChange={(e) => setOrganization(e.target.value)}
            placeholder="e.g., National Science Foundation / Host University"
          />
        </div>

        <div className="field">
          <label htmlFor="opp-url">Official Application / Source URL *</label>
          <input
            id="opp-url"
            type="url"
            required
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            placeholder="https://..."
          />
        </div>

        <div className="field">
          <label htmlFor="opp-deadline">Deadline Summary *</label>
          <input
            id="opp-deadline"
            required
            value={deadline}
            onChange={(e) => setDeadline(e.target.value)}
            placeholder="e.g., February 1, 2027"
          />
        </div>

        <div className="field">
          <label htmlFor="opp-deadline-iso">
            Optional Sortable Deadline Date (YYYY-MM-DD)
          </label>
          <input
            id="opp-deadline-iso"
            type="date"
            value={deadlineIso}
            onChange={(e) => setDeadlineIso(e.target.value)}
          />
        </div>

        <div className="field">
          <label htmlFor="opp-category">Category *</label>
          <select
            id="opp-category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            <option value="Summer Research">Summer Research</option>
            <option value="Fellowship">Fellowship</option>
            <option value="Scholarship">Scholarship</option>
            <option value="National Lab Internship">National Lab Internship</option>
            <option value="Portal / Directory">Portal / Directory</option>
          </select>
        </div>

        <div className="field">
          <label htmlFor="opp-source">Source Name *</label>
          <input
            id="opp-source"
            required
            value={sourceName}
            onChange={(e) => setSourceName(e.target.value)}
            placeholder="e.g., NSF ETAP, Pathways to Science, NIH OITE"
          />
        </div>

        <div className="field">
          <label htmlFor="opp-disciplines">
            Disciplines (comma-separated)
          </label>
          <input
            id="opp-disciplines"
            value={disciplinesText}
            onChange={(e) => setDisciplinesText(e.target.value)}
            placeholder="STEM, Biology, Computer Science"
          />
        </div>

        <div className="field">
          <label htmlFor="opp-funding">Funding / Stipend Summary *</label>
          <input
            id="opp-funding"
            required
            value={fundingSummary}
            onChange={(e) => setFundingSummary(e.target.value)}
            placeholder="e.g., $7,000 stipend plus campus housing and travel"
          />
        </div>

        <div className="field">
          <label htmlFor="opp-eligibility">Eligibility Requirements *</label>
          <textarea
            id="opp-eligibility"
            rows={3}
            required
            value={eligibility}
            onChange={(e) => setEligibility(e.target.value)}
            placeholder="Highlight undergraduate standing, GPA, citizenship..."
          />
        </div>

        <div className="field">
          <label htmlFor="opp-description">Short Description *</label>
          <textarea
            id="opp-description"
            rows={3}
            required
            value={description}
            onChange={(e) => setDescription(e.target.value)}
          />
        </div>

        <label className="checkbox-field" style={{ paddingTop: 0 }}>
          <input
            type="checkbox"
            checked={undergraduateEligible}
            onChange={(e) => setUndergraduateEligible(e.target.checked)}
          />
          Confirmed undergraduate eligible
        </label>

        <button type="submit" className="btn" disabled={submitting}>
          {submitting ? "Submitting..." : "Submit Opportunity"}
        </button>
      </form>
    </section>
  );
}

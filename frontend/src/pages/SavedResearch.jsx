import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import {
  getAllSavedResearch,
  summarizeSavedResearch,
  compareSavedResearch,
} from "../services/api";
import { formatAPA, formatIEEE, copyText } from "../utils/citations";

export default function SavedResearch() {
  const [searchParams, setSearchParams] = useSearchParams();
  const selectedProjectId = searchParams.get("project_id") || "all";
  const [savedResearch, setSavedResearch] = useState([]);
  const [loading, setLoading] = useState(true);
  const [copyMessage, setCopyMessage] = useState("");
  const [selectedIds, setSelectedIds] = useState([]);
  const [compareLoading, setCompareLoading] = useState(false);
  const [compareResult, setCompareResult] = useState(null);
  const [compareError, setCompareError] = useState("");

  useEffect(() => {
    async function loadSavedResearch() {
      try {
        const response = await getAllSavedResearch();

        if (response.success) {
          setSavedResearch(response.saved_research || []);
        }
      } catch (error) {
        console.error("Failed to load saved research:", error);
      } finally {
        setLoading(false);
      }
    }

    loadSavedResearch();
  }, []);

  const projectOptions = Array.from(
    new Map(
      savedResearch.map((item) => [
        String(item.project_id),
        item.project_title,
      ])
    ),
    ([id, title]) => ({ id, title })
  );

  const filteredResearch =
    selectedProjectId === "all"
      ? savedResearch
      : savedResearch.filter(
          (item) => String(item.project_id) === selectedProjectId
        );

  function toggleSelect(id) {
    setSelectedIds((current) =>
      current.includes(id)
        ? current.filter((item) => item !== id)
        : current.length < 3
        ? [...current, id]
        : current
    );
  }

  async function runCompare() {
    try {
      setCompareLoading(true);
      setCompareError("");
      setCompareResult(null);

      const data = await compareSavedResearch(selectedIds);

      if (!data.success) {
        throw new Error(data.message || "Comparison failed.");
      }

      setCompareResult(data);
    } catch (err) {
      console.error(err);
      setCompareError(err.message || "Comparison failed.");
    } finally {
      setCompareLoading(false);
    }
  }

  async function copyAll(style) {
    const text = filteredResearch
      .map((item, index) =>
        style === "apa" ? formatAPA(item) : formatIEEE(item, index + 1)
      )
      .join("\n\n");

    const ok = await copyText(text);
    setCopyMessage(ok ? "Copied all references!" : "Copy failed");
    setTimeout(() => setCopyMessage(""), 2000);
  }

  return (
    <div className="min-h-screen bg-[#241044]">
      <Navbar />

      <main className="mx-auto max-w-7xl px-6 py-10">
        <div className="mb-10">
          <p className="mb-2 text-sm font-semibold uppercase tracking-[0.2em] text-pink-300">
            Research workspace
          </p>

          <h1 className="text-4xl font-bold text-white">
            Saved Research
          </h1>

          <p className="mt-3 max-w-2xl text-white/70">
            Research resources you saved while exploring your projects.
          </p>
        </div>

        {projectOptions.length > 1 && (
          <div className="mb-6 flex flex-wrap items-center gap-3">
            <label htmlFor="saved-research-project" className="text-sm font-semibold text-white">
              Filter by project
            </label>
            <select
              id="saved-research-project"
              value={selectedProjectId}
              onChange={(event) => {
                setSelectedIds([]);
                setCompareResult(null);
                setCompareError("");
                const next = new URLSearchParams(searchParams);
                if (event.target.value === "all") {
                  next.delete("project_id");
                } else {
                  next.set("project_id", event.target.value);
                }
                setSearchParams(next);
              }}
              className="rounded-xl bg-white px-4 py-2 text-sm font-semibold text-[#3d4258] outline-none"
            >
              <option value="all">All projects</option>
              {projectOptions.map((project) => (
                <option key={project.id} value={project.id}>
                  {project.title}
                </option>
              ))}
            </select>
          </div>
        )}

        {filteredResearch.length > 0 && (
          <div className="mb-6 flex flex-wrap gap-3">
            <button
              onClick={() => copyAll("apa")}
              className="rounded-xl bg-white/15 px-5 py-2 text-sm font-semibold text-white hover:bg-white/25"
            >
              Copy all references (APA)
            </button>
            <button
              onClick={() => copyAll("ieee")}
              className="rounded-xl bg-white/15 px-5 py-2 text-sm font-semibold text-white hover:bg-white/25"
            >
              Copy all references (IEEE)
            </button>
            {copyMessage && (
              <span className="self-center text-sm font-semibold text-pink-200">
                {copyMessage}
              </span>
            )}
          </div>
        )}

        {filteredResearch.length > 1 && (
          <div className="mb-6 rounded-3xl bg-white p-5 shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <p className="text-sm text-[#5a6078]">
                Tick 2-3 papers with the <b>Compare</b> box, then compare
                them ({selectedIds.length} selected).
              </p>

              <button
                onClick={runCompare}
                disabled={
                  selectedIds.length < 2 || compareLoading
                }
                className="rounded-xl bg-purple-600 px-5 py-2 text-sm font-semibold text-white hover:bg-purple-700 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {compareLoading
                  ? "Comparing... (about 1-2 minutes)"
                  : "Compare selected"}
              </button>
            </div>

            {compareError && (
              <p className="mt-4 rounded-xl bg-red-50 p-3 text-sm text-red-700">
                {compareError}
              </p>
            )}

            {compareResult && (
              <div className="mt-4 space-y-3 text-sm leading-6 text-[#3d4258]">
                <ol className="list-decimal pl-5 text-[#68708a]">
                  {compareResult.titles.map((title, index) => (
                    <li key={index}>{title}</li>
                  ))}
                </ol>

                {[
                  ["Similarities", "similarities"],
                  ["Differences", "differences"],
                  ["Strengths and limits", "strengths_limits"],
                  ["Best fit for your project", "best_fit"],
                ].map(([label, key]) => (
                  <div key={key} className="rounded-2xl bg-[#f3f0fb] p-4">
                    <p className="font-semibold text-purple-700">
                      {label}
                    </p>
                    <p>{compareResult.comparison[key]}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {loading ? (
          <div className="rounded-3xl bg-white/70 p-8 text-center shadow-2xl backdrop-blur-2xl">
            <p className="text-slate-600">
              Loading saved research...
            </p>
          </div>
        ) : filteredResearch.length === 0 ? (
          <div className="rounded-3xl border border-white/40 bg-white/70 p-10 text-center shadow-2xl backdrop-blur-2xl">
            <h2 className="text-2xl font-semibold text-[#17152f]">
              {savedResearch.length === 0 ? "No saved research yet" : "No saved research for this project"}
            </h2>

            <p className="mx-auto mt-3 max-w-xl text-[#5a6078]">
              {savedResearch.length === 0
                ? "When you save a useful research paper, dataset, repository, or other resource from Research Hub, it will appear here."
                : "Choose another project from the filter above to view its saved resources."}
            </p>

            <Link
              to="/my-projects"
              className="mt-6 inline-block rounded-xl bg-purple-600 px-6 py-3 font-semibold text-white transition hover:bg-purple-700"
            >
              Explore My Projects
            </Link>
          </div>
        ) : (
          <div className="grid gap-5">
            {filteredResearch.map((item) => (
  <div
    key={item.id}
    className="rounded-3xl border border-white/40 bg-white/70 p-6 shadow-2xl backdrop-blur-2xl"
  >
    <div className="mb-3 flex items-center justify-between">
      <span className="rounded-full bg-purple-100 px-3 py-1 text-xs font-semibold text-purple-700">
        {item.source}
      </span>

      {item.relevance_score !== null &&
        item.relevance_score !== undefined && (
          <span className="text-sm font-semibold text-purple-600">
            {item.relevance_score}% relevant
          </span>
        )}
    </div>

    <h2 className="text-xl font-semibold text-[#17152f]">
      {item.title}
    </h2>

    <p className="mt-2 text-sm font-medium text-purple-600">
      Project: {item.project_title}
    </p>

    <p className="mt-3 line-clamp-3 text-[#5a6078]">
  {item.description || "No description available."}
</p>

    <ResearchTools
      item={item}
      selected={selectedIds.includes(item.id)}
      onToggle={() => toggleSelect(item.id)}
    />

    <CitationBox item={item} />

    <div className="mt-5 flex items-center justify-between border-t border-slate-200 pt-4">
      <span className="text-sm text-slate-500">
        {item.published_date || "Date unavailable"}
      </span>

      {item.url && (
        <a
          href={item.url}
          target="_blank"
          rel="noopener noreferrer"
          className="font-semibold text-purple-600 hover:text-purple-800"
        >
          Open Resource →
        </a>
      )}
    </div>
  </div>
))}
          </div>
        )}
      </main>
    </div>
  );
}

function CitationBox({ item }) {
  const [style, setStyle] = useState("apa");
  const [copied, setCopied] = useState(false);

  const text =
    style === "apa" ? formatAPA(item) : formatIEEE(item, 1);

  async function copy() {
    const ok = await copyText(text);
    setCopied(ok ? "yes" : "failed");
    setTimeout(() => setCopied(false), 1500);
  }

  return (
    <div className="mt-4 rounded-2xl bg-[#f3f0fb] p-4">
      <div className="mb-2 flex items-center justify-between">
        <div className="flex gap-2">
          {["apa", "ieee"].map((option) => (
            <button
              key={option}
              onClick={() => setStyle(option)}
              className={`rounded-full px-3 py-1 text-xs font-semibold ${
                style === option
                  ? "bg-purple-600 text-white"
                  : "bg-white text-purple-700"
              }`}
            >
              {option.toUpperCase()}
            </button>
          ))}
        </div>

        <button
          onClick={copy}
          className="text-xs font-semibold text-purple-700 hover:text-purple-900"
        >
          {copied === "yes" ? "Copied!" : copied === "failed" ? "Copy failed" : "Copy"}
        </button>
      </div>

      <p className="break-words text-sm leading-6 text-[#3d4258]">
        {text}
      </p>
    </div>
  );
}

function ResearchTools({ item, selected, onToggle }) {
  const [loading, setLoading] = useState(false);
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");

  async function summarize() {
    try {
      setLoading(true);
      setError("");

      const data = await summarizeSavedResearch(item.id);

      if (!data.success) {
        throw new Error(data.message || "Summary failed.");
      }

      setSummary(data.summary);
    } catch (err) {
      console.error(err);
      setError(err.message || "Summary failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mt-4">
      <div className="flex flex-wrap items-center gap-4">
        <button
          onClick={summarize}
          disabled={loading}
          className="rounded-xl bg-purple-600 px-4 py-2 text-sm font-semibold text-white hover:bg-purple-700 disabled:opacity-50"
        >
          {loading
            ? "Summarizing... (about 1 minute)"
            : summary
            ? "Summarize again"
            : "Summarize"}
        </button>

        <label className="flex cursor-pointer items-center gap-2 text-sm font-semibold text-[#3d4258]">
          <input
            type="checkbox"
            checked={selected}
            onChange={onToggle}
          />
          Compare
        </label>
      </div>

      {error && (
        <p className="mt-3 rounded-xl bg-red-50 p-3 text-sm text-red-700">
          {error}
        </p>
      )}

      {summary && (
        <div className="mt-3 rounded-2xl bg-[#f3f0fb] p-4 text-sm leading-6 text-[#3d4258]">
          <p>{summary.summary}</p>

          {summary.key_points.length > 0 && (
            <ul className="mt-2 list-disc pl-5">
              {summary.key_points.map((point, index) => (
                <li key={index}>{point}</li>
              ))}
            </ul>
          )}

          <p className="mt-2 text-[#68708a]">
            <b>Relevance:</b> {summary.relevance}
          </p>
        </div>
      )}
    </div>
  );
}

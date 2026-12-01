import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import {
  getProjectResearch,
  runProjectResearch,
  saveResearch,
  getSavedResearch,
  generateResearchInsight,
  getResearchInsight,
  generateResearchGap
} from "../services/api";

const sourceStyles = {

  arxiv: {
    label: "arXiv",
    accent: "border-indigo-400/40 bg-indigo-400/10",
    text: "text-indigo-300",
  },
  crossref: {
    label: "Crossref",
    accent: "border-blue-400/40 bg-blue-400/10",
    text: "text-blue-300",
  },
  doaj: {
    label: "DOAJ",
    accent: "border-green-400/40 bg-green-400/10",
    text: "text-green-300",
  },
  github: {
    label: "GitHub",
    accent: "border-gray-400/40 bg-gray-400/10",
    text: "text-gray-200",
  },
  openalex: {
    label: "OpenAlex",
    accent: "border-purple-400/40 bg-purple-400/10",
    text: "text-purple-300",
  },
  pubmed: {
    label: "PubMed",
    accent: "border-red-400/40 bg-red-400/10",
    text: "text-red-300",
  },
  kaggle: {
    label: "Kaggle",
    accent: "border-orange-400/40 bg-orange-400/10",
    text: "text-orange-300",
  },
  huggingface: {
    label: "Hugging Face",
    accent: "border-yellow-400/40 bg-yellow-400/10",
    text: "text-yellow-300",
  },
  zenodo: {
    label: "Zenodo",
    accent: "border-cyan-400/40 bg-cyan-400/10",
    text: "text-cyan-300",
  },
  openaire: {
    label: "OpenAIRE",
    accent: "border-pink-400/40 bg-pink-400/10",
    text: "text-pink-300",
  },
};

function getSourceStyle(source) {
  const key = String(source || "").toLowerCase();

  return (
    sourceStyles[key] || {
      label: source || "Research",
      accent: "border-white/20 bg-white/10",
      text: "text-white",
    }
  );
}

function Research() {
  const { projectId } = useParams();

  const [results, setResults] = useState([]);
  const [totalResources, setTotalResources] = useState(0);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const [savingId, setSavingId] = useState(null);
  const [savedIds, setSavedIds] = useState([]); 
  const [savedLoading, setSavedLoading] = useState(true);
  const [insightLoadingId, setInsightLoadingId] = useState(null);
  const [insight, setInsight] = useState(null);
  const [insightResultId, setInsightResultId] = useState(null);


  async function loadResearch() {
    setLoading(true);
    setSavedLoading(true);
    setError("");
  
    const response = await getProjectResearch(projectId);
  
    if (response.success) {
      setResults(response.results || []);
      setTotalResources(response.total_resources || 0);
  
      const savedResponse = await getSavedResearch(projectId);
  
      if (savedResponse.success) {
        setSavedIds(savedResponse.saved_ids || []);
      } else {
        setError(
          savedResponse.message || "Unable to load saved research."
        );
      }
    } else {
      setError(
        response.message || "Unable to load research."
      );
    }
  
    setLoading(false);
    setSavedLoading(false);
  }

  async function startResearch() {
    setRunning(true);
    setError("");
  
    try {
      // Step 1: Run the research discovery pipeline
      const response = await runProjectResearch(projectId);
  
      if (!response.success) {
        throw new Error(
          response.message || "Research pipeline failed."
        );
      }
  
      // Step 2: Generate/update Research Intelligence
      const gapResponse = await generateResearchGap(projectId);
  
      if (!gapResponse.success) {
        throw new Error(
          gapResponse.message ||
            "Research completed, but Research Intelligence could not be updated."
        );
      }
  
      // Step 3: Refresh research resources
      await loadResearch();
  
    } catch (err) {
      console.error("Research error:", err);
      setError(err.message || "Unable to complete research.");
    } finally {
      setRunning(false);
    }
  }
  async function handleSaveResearch(researchResultId) {
    setSavingId(researchResultId);
    setSavedLoading(true);
    setError("");
  
    try {
      const response = await saveResearch(
        projectId,
        researchResultId
      );
  
      if (response.success) {
        setSavedIds((previous) => [
          ...previous,
          researchResultId,
        ]);
      } else {
        setError(
          response.message || "Unable to save research."
        );
      }
    } catch (error) {
      setError("Unable to save research.");
    }
  
    setSavingId(null);
    setSavedLoading(false);
  }

  async function handleResearchInsight(researchResultId) {
    setInsightLoadingId(researchResultId);
    setError("");
  
    try {
      const response = await generateResearchInsight(
        projectId,
        researchResultId
      );
  
      if (response.success) {
        setInsight(response.insight);
        setInsightResultId(researchResultId);
      } else {
        setError(
          response.message || "Unable to generate research insight."
        );
      }
    } catch (error) {
      setError("Unable to generate research insight.");
    }
  
    setInsightLoadingId(null);
  }
  
  useEffect(() => {
    loadResearch();
  }, [projectId]);

  return (
    <div className="min-h-screen bg-[#241044] text-white">
      <Navbar />

      <main className="mx-auto max-w-7xl px-6 pb-16 pt-8 lg:px-8">
        <section className="relative overflow-hidden rounded-3xl border border-white/10 bg-white/[0.07] p-8 shadow-2xl backdrop-blur-xl">
          <div className="pointer-events-none absolute -right-24 -top-24 h-72 w-72 rounded-full bg-cyan-400/20 blur-3xl" />
          <div className="pointer-events-none absolute -bottom-24 -left-24 h-72 w-72 rounded-full bg-pink-500/20 blur-3xl" />

          <div className="relative">
            <div className="mb-3 inline-flex rounded-full border border-cyan-300/20 bg-cyan-300/10 px-4 py-2 text-xs font-bold uppercase tracking-[0.2em] text-cyan-200">
              Research Hub
            </div>

            <div className="flex flex-col justify-between gap-6 lg:flex-row lg:items-end">
              <div>
                <h1 className="text-4xl font-black tracking-tight sm:text-5xl">
                  Research Discovery
                </h1>

                <p className="mt-4 max-w-2xl text-base leading-7 text-white/65">
                  Discover the most relevant research, datasets,
                  repositories, and scholarly resources for your project.
                </p>
              </div>

              <div className="flex flex-wrap gap-3">
  <button
    type="button"
    onClick={startResearch}
    disabled={running}
    className="rounded-2xl bg-gradient-to-r from-pink-500 via-purple-500 to-cyan-400 px-6 py-3 font-bold text-white shadow-lg transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
  >
    {running
      ? "Researching..."
      : "Run Research Again"}
  </button>

  <button
    type="button"
    onClick={() =>
      window.location.href = `/projects/${projectId}/research-gap`
    }
    className="rounded-2xl border border-cyan-300/30 bg-cyan-300/10 px-6 py-3 font-bold text-cyan-200 transition hover:-translate-y-0.5 hover:bg-cyan-300/20"
  >
    Research Intelligence →
  </button>
  <button
    type="button"
    onClick={() =>
      window.location.href = `/saved-research?project_id=${projectId}`
    }
    className="rounded-2xl border border-white/15 bg-white/10 px-6 py-3 font-bold text-white transition hover:bg-white/20"
  >
    Saved Research →
  </button>
</div>
            </div>
          </div>
        </section>

        {error && (
          <div className="mt-6 rounded-2xl border border-red-400/30 bg-red-400/10 px-5 py-4 text-sm text-red-200">
            {error}
          </div>
        )}

        {loading ? (
          <section className="mt-8 rounded-3xl border border-white/10 bg-white/[0.07] p-12 text-center backdrop-blur-xl">
            <div className="mx-auto h-10 w-10 animate-spin rounded-full border-4 border-white/20 border-t-cyan-300" />

            <h2 className="mt-5 text-xl font-bold">
              Loading research...
            </h2>

            <p className="mt-2 text-sm text-white/50">
              Preparing your research resources.
            </p>
          </section>
        ) : results.length === 0 ? (
          <section className="mt-8 rounded-3xl border border-white/10 bg-white/[0.07] p-12 text-center backdrop-blur-xl">
            <div className="text-5xl">🔎</div>

            <h2 className="mt-5 text-2xl font-black">
              No research found
            </h2>

            <p className="mx-auto mt-3 max-w-lg text-sm leading-6 text-white/55">
              Start the master research engine to discover relevant
              resources across the connected research sources.
            </p>

            <button
              type="button"
              onClick={startResearch}
              disabled={running}
              className="mt-7 rounded-2xl bg-gradient-to-r from-pink-500 via-purple-500 to-cyan-400 px-6 py-3 font-bold shadow-lg transition hover:-translate-y-0.5 disabled:opacity-60"
            >
              {running ? "Researching..." : "Start Research"}
            </button>
          </section>
        ) : (
          <>
            <section className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div className="rounded-2xl border border-white/10 bg-white/[0.07] p-5 backdrop-blur-xl">
                <p className="text-xs font-bold uppercase tracking-wider text-white/45">
                  Total Resources
                </p>
                <p className="mt-2 text-3xl font-black">
                 {totalResources}
                </p>
              </div>

              <div className="rounded-2xl border border-white/10 bg-white/[0.07] p-5 backdrop-blur-xl">
                <p className="text-xs font-bold uppercase tracking-wider text-white/45">
                  Sources
                </p>
                <p className="mt-2 text-3xl font-black">
  10
</p>
              </div>

              <div className="rounded-2xl border border-white/10 bg-white/[0.07] p-5 backdrop-blur-xl">
                <p className="text-xs font-bold uppercase tracking-wider text-white/45">
                  Ranked Results
                </p>
                <p className="mt-2 text-3xl font-black">
  {results.length}
</p>
              </div>

              <div className="rounded-2xl border border-cyan-300/20 bg-cyan-300/10 p-5 backdrop-blur-xl">
                <p className="text-xs font-bold uppercase tracking-wider text-cyan-200/70">
                  Master Limit
                </p>
                <p className="mt-2 text-3xl font-black text-cyan-200">
                  20
                </p>
              </div>
            </section>

            <section className="mt-8">
              <div className="mb-5 flex items-center justify-between">
              {insight && (
  <section className="mt-8 rounded-3xl border border-cyan-300/20 bg-white/[0.07] p-8 shadow-2xl backdrop-blur-xl">
    <div className="flex items-start justify-between gap-4">
      <div>
        <span className="inline-flex rounded-full border border-cyan-300/20 bg-cyan-300/10 px-4 py-2 text-xs font-bold uppercase tracking-[0.2em] text-cyan-200">
          Research Insight
        </span>

        <h2 className="mt-4 text-3xl font-black">
          AI Research Analysis
        </h2>

        <p className="mt-2 text-sm text-white/50">
          AI-generated analysis of the selected research resource.
        </p>
      </div>

      <button
        type="button"
        onClick={() => {
          setInsight(null);
          setInsightResultId(null);
        }}
        className="rounded-xl bg-white/10 px-4 py-2 text-sm font-bold text-white/70 transition hover:bg-white/20"
      >
        Close
      </button>
    </div>

    <div className="mt-8 grid gap-5 md:grid-cols-2">
      <div className="rounded-2xl border border-white/10 bg-white/[0.05] p-5">
        <p className="text-xs font-bold uppercase tracking-wider text-white/40">
          Project Relevance
        </p>

        <p className="mt-2 text-4xl font-black text-cyan-300">
          {insight.relevance_score ?? "—"}
          <span className="text-lg text-white/40">/100</span>
        </p>

        <p className="mt-2 text-sm font-bold text-white/70">
          {insight.relevance_level || "Not available"}
        </p>
      </div>

      <div className="rounded-2xl border border-white/10 bg-white/[0.05] p-5">
        <p className="text-xs font-bold uppercase tracking-wider text-white/40">
          Why Useful
        </p>

        <p className="mt-3 text-sm leading-6 text-white/65">
          {insight.why_useful || "No explanation available."}
        </p>
      </div>
    </div>

    <div className="mt-5 grid gap-5 md:grid-cols-2">
      <div className="rounded-2xl border border-white/10 bg-white/[0.05] p-5">
        <p className="text-xs font-bold uppercase tracking-wider text-white/40">
          What Matches
        </p>

        <ul className="mt-3 space-y-2 text-sm leading-6 text-white/65">
          {(insight.matches || []).map((item, index) => (
            <li key={index}>• {item}</li>
          ))}
        </ul>
      </div>

      <div className="rounded-2xl border border-white/10 bg-white/[0.05] p-5">
        <p className="text-xs font-bold uppercase tracking-wider text-white/40">
          What Differs
        </p>

        <ul className="mt-3 space-y-2 text-sm leading-6 text-white/65">
          {(insight.differences || []).map((item, index) => (
            <li key={index}>• {item}</li>
          ))}
        </ul>
      </div>
    </div>

    <div className="mt-5 rounded-2xl border border-white/10 bg-white/[0.05] p-5">
      <p className="text-xs font-bold uppercase tracking-wider text-white/40">
        Existing Approach
      </p>

      <p className="mt-3 text-sm leading-6 text-white/65">
        {insight.existing_approach || "No approach information available."}
      </p>
    </div>

    <div className="mt-5 grid gap-5 md:grid-cols-2">
      <div className="rounded-2xl border border-white/10 bg-white/[0.05] p-5">
        <p className="text-xs font-bold uppercase tracking-wider text-white/40">
          Limitations
        </p>

        <ul className="mt-3 space-y-2 text-sm leading-6 text-white/65">
          {(insight.limitations || []).map((item, index) => (
            <li key={index}>• {item}</li>
          ))}
        </ul>
      </div>

      <div className="rounded-2xl border border-cyan-300/20 bg-cyan-300/5 p-5">
        <p className="text-xs font-bold uppercase tracking-wider text-cyan-200/70">
          Innovation Opportunities
        </p>

        <ul className="mt-3 space-y-2 text-sm leading-6 text-white/70">
          {(insight.innovation_opportunities || []).map(
            (item, index) => (
              <li key={index}>• {item}</li>
            )
          )}
        </ul>
      </div>
    </div>
  </section>
)}
                <div>
                  <h2 className="text-2xl font-black">
                    Research Resources
                  </h2>

                  <p className="mt-1 text-sm text-white/50">
                    Your highest-ranked research resources.
                  </p>
                </div>

                <span className="rounded-full border border-white/10 bg-white/10 px-4 py-2 text-xs font-bold text-white/65">
                  {results.length} results
                </span>
              </div>

              <div className="grid gap-5 lg:grid-cols-2">
                {results.map((result, index) => {
                  const source = getSourceStyle(
                    result.source
                  );

                  return (
                    <article
                      key={result.id || index}
                      className="group relative overflow-hidden rounded-3xl border border-white/10 bg-white/[0.08] p-6 shadow-xl backdrop-blur-xl transition duration-300 hover:-translate-y-1 hover:border-white/20 hover:bg-white/[0.11]"
                    >
                      <div className="flex items-start justify-between gap-4">
                        <span
                          className={`rounded-full border px-3 py-1 text-xs font-bold ${source.accent} ${source.text}`}
                        >
                          {source.label}
                        </span>

                        <span className="rounded-full bg-white/10 px-3 py-1 text-xs font-bold text-white/60">
                          #{index + 1}
                        </span>
                      </div>

                      <h3 className="mt-5 text-xl font-black leading-7 text-white transition group-hover:text-cyan-100">
                        {result.title || "Untitled resource"}
                      </h3>

                      {result.description && (
                        <p className="mt-3 line-clamp-4 text-sm leading-6 text-white/55">
                          {result.description}
                        </p>
                      )}

                      <div className="mt-5 space-y-2 text-xs text-white/45">
                        {result.authors && (
                          <p>
                            <span className="font-bold text-white/65">
                              Authors:
                            </span>{" "}
                            {result.authors}
                          </p>
                        )}

                        {result.published_date && (
                          <p>
                            <span className="font-bold text-white/65">
                              Published:
                            </span>{" "}
                            {result.published_date}
                          </p>
                        )}

                        {result.research_phrase && (
                          <p>
                            <span className="font-bold text-white/65">
                              Research phrase:
                            </span>{" "}
                            {result.research_phrase}
                          </p>
                        )}
                      </div>

                      <div className="mt-6 flex items-center justify-between gap-4">
                      <button
  type="button"
  onClick={() => handleResearchInsight(result.id)}
  disabled={insightLoadingId === result.id}
  className="rounded-xl bg-gradient-to-r from-cyan-400 to-blue-500 px-4 py-2.5 text-sm font-bold text-white shadow-lg transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
>
  {insightLoadingId === result.id
    ? "Analyzing..."
    : "Research Insight"}
</button>
                      <button
                        type="button"
  onClick={() => handleSaveResearch(result.id)}
  disabled={
    savingId === result.id ||
    savedIds.includes(result.id)
  }
  className="rounded-xl bg-gradient-to-r from-orange-400 to-pink-500 px-4 py-2.5 text-sm font-bold text-white shadow-lg transition hover:-translate-y-0.5 disabled:cursor-not-allowed disabled:opacity-60"
>
  {savingId === result.id
    ? "Saving..."
    : savedIds.includes(result.id)
    ? "✓ Saved"
    : "Save Research"}
                        </button>
                        <div>
                          <p className="text-[11px] font-bold uppercase tracking-wider text-white/35">
                            Relevance
                          </p>

                          <p className="mt-1 text-lg font-black text-cyan-300">
                            {result.relevance_score !== null &&
                            result.relevance_score !== undefined
                              ? Number(
                                  result.relevance_score
                                ).toFixed(1)
                              : "—"}
                          </p>
                        </div>

                        {result.url ? (
                          <a
                            href={result.url}
                            target="_blank"
                            rel="noreferrer"
                            className="rounded-xl bg-white/10 px-4 py-2.5 text-sm font-bold text-white transition hover:bg-white/20"
                          >
                            Open Resource →
                          </a>
                        ) : (
                          <span className="rounded-xl bg-white/5 px-4 py-2.5 text-sm font-bold text-white/30">
                            No URL
                          </span>
                        )}
                      </div>
                    </article>
                  );
                })}
              </div>
            </section>
          </>
        )}
      </main>
    </div>
  );
}

export default Research;
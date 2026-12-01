import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import {
  getResearchGap,
  generateResearchGap,
} from "../services/api";

function ResearchGap() {
  const { projectId } = useParams();

  const [gap, setGap] = useState(null);
  const [landscape, setLandscape] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [activeStage, setActiveStage] = useState(2);
  const [elapsed, setElapsed] = useState(0);

  const analysisStages = [
    {
      title: "Project context loaded",
      description:
        "Project analysis and research phrases prepared.",
    },
    {
      title: "Research evidence collected",
      description:
        "Retrieved research resources are being examined.",
    },
    {
      title: "Research landscape",
      description:
        "Comparing research problems, approaches, and contexts.",
    },
    {
      title: "Research gap",
      description:
        "Identifying what existing research does not sufficiently address.",
    },
    {
      title: "Project contribution",
      description:
        "Determining realistic capabilities the project could contribute.",
    },
    {
      title: "Development direction",
      description:
        "Connecting the research gap to a practical project approach.",
    },
  ];

  useEffect(() => {
    if (projectId) {
      loadSavedOrGenerate();
    }
  }, [projectId]);
  
  async function loadSavedOrGenerate() {
    try {
      setLoading(true);
      setError("");
  
      const response = await getResearchGap(projectId);
  
      if (!response.success) {
        setGap(null);
        setLandscape([]);
        setError(
          response.message ||
            "No saved Research Intelligence analysis found. Please run Research first."
        );
        return;
      }
  
      setGap(response.gap);
      setLandscape(
        Array.isArray(response.landscape) ? response.landscape : []
      );
      setActiveStage(analysisStages.length - 1);
    } catch (err) {
      console.error(err);
      setError("Unable to load saved Research Intelligence.");
    } finally {
      setLoading(false);
    }
  }

  /*
   * Visual analysis stages.
   *
   * These stages are only a UI indicator.
   * They do not claim to represent the actual internal
   * progress of Ollama.
   */
  useEffect(() => {
    if (!loading) return;

    setActiveStage(2);
    setElapsed(0);

    const clock = setInterval(() => {
      setElapsed((value) => value + 1);
    }, 1000);

    const interval = setInterval(() => {
      setActiveStage((current) => {
        if (current >= analysisStages.length - 1) {
          return current;
        }

        return current + 1;
      });
    }, 30000);

    return () => {
      clearInterval(interval);
      clearInterval(clock);
    };
  }, [loading]);

  async function generateGap() {
    try {
      setLoading(true);
      setError("");
  
      const response = await generateResearchGap(projectId);
  
      if (!response.success) {
        throw new Error(
          response.message || "Failed to generate research intelligence."
        );
      }
  
      setGap(response.gap);
      setLandscape(
        Array.isArray(response.landscape) ? response.landscape : []
      );
      setActiveStage(analysisStages.length - 1);
    } catch (err) {
      console.error(err);
      setError(
        err.message || "Unable to generate research intelligence."
      );
    } finally {
      setLoading(false);
    }
  }

  function parseArray(value) {
    if (Array.isArray(value)) {
      return value;
    }

    if (typeof value === "string") {
      try {
        const parsed = JSON.parse(value);

        if (Array.isArray(parsed)) {
          return parsed;
        }
      } catch {
        return [value];
      }
    }

    return [];
  }

  function renderList(value) {
    const items = parseArray(value);

    if (items.length === 0) {
      return (
        <p className="text-sm leading-7 text-[#68708a]">
          No specific opportunities were identified.
        </p>
      );
    }

    return (
      <div className="space-y-4">
        {items.map((item, index) => (
          <div
            key={index}
            className="rounded-2xl border border-[#e6e3f5] bg-white p-5"
          >
            <div className="flex gap-4">
              <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-[#eee9ff] text-sm font-bold text-[#6d3df5]">
                {String(index + 1).padStart(2, "0")}
              </div>

              <p className="text-sm leading-7 text-[#454b63]">
                {item}
              </p>
            </div>
          </div>
        ))}
      </div>
    );
  }

  /*
   * ========================================================
   * LOADING / AI ANALYSIS SCREEN
   * ========================================================
   */

  if (loading) {
    return (
      <div className="min-h-screen bg-[#241044]">
        <Navbar />

        <main className="mx-auto max-w-5xl px-6 py-16">
          <div className="overflow-hidden rounded-3xl bg-white shadow-2xl">

            {/* Header */}
            <div className="border-b border-[#eeeaf7] px-8 py-8 md:px-10">
              <p className="text-xs font-bold uppercase tracking-[0.2em] text-[#7652e8]">
                AI Research Analysis
              </p>

              <h1 className="mt-3 text-3xl font-bold text-[#241044] md:text-4xl">
                Research Intelligence
              </h1>

              <p className="mt-3 max-w-2xl text-sm leading-7 text-[#68708a]">
                InnovaAI is analyzing the collected research to identify
                meaningful patterns, limitations, research gaps, and possible
                development directions for your project.
              </p>
            </div>

            {/* Analysis status */}
            <div className="px-8 py-10 md:px-10">

              {/* Current activity */}
              <div className="flex items-center gap-5">
                <div className="relative flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-[#eee9ff]">
                  <div className="absolute h-9 w-9 animate-spin rounded-full border-2 border-[#d9d0ff] border-t-[#6d3df5]" />

                  <div className="h-3 w-3 rounded-full bg-[#6d3df5]" />
                </div>

                <div>
                  <h2 className="text-xl font-bold text-[#30264a]">
                    {analysisStages[activeStage]?.title ||
                      "Analyzing research"}
                  </h2>

                  <p className="mt-1 text-sm text-[#7b8197]">
                    {analysisStages[activeStage]?.description ||
                      "Comparing the collected research."}
                  </p>
                </div>
              </div>

              {/* Progress visualization */}
              <div className="mt-9">
                <div className="h-2 overflow-hidden rounded-full bg-[#eeeaf7]">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-[#6d3df5] to-[#9b6cff] transition-all duration-700"
                    style={{
                      width: `${Math.max(
                        18,
                        ((activeStage + 1) /
                          analysisStages.length) *
                          100
                      )}%`,
                    }}
                  />
                </div>

                <div className="mt-3 flex items-center justify-between text-xs text-[#858ba0]">
                  <span>
                    AI analysis in progress (usually 2-3 minutes) ·{" "}
                    {Math.floor(elapsed / 60)}:
                    {String(elapsed % 60).padStart(2, "0")}
                  </span>

                  <span>
                    Stage {Math.min(
                      activeStage + 1,
                      analysisStages.length
                    )}{" "}
                    of {analysisStages.length}
                  </span>
                </div>
              </div>

              {/* Analysis stages */}
              <div className="mt-10 space-y-3">
                {analysisStages.map((stage, index) => {
                  let status = "pending";

                  if (index < activeStage) {
                    status = "complete";
                  } else if (index === activeStage) {
                    status = "active";
                  }

                  return (
                    <AnalysisStep
                      key={stage.title}
                      status={status}
                      title={stage.title}
                      description={stage.description}
                    />
                  );
                })}
              </div>

              {/* Information box */}
              <div className="mt-9 rounded-2xl border border-[#e7e3f4] bg-[#faf9fd] px-5 py-4">
                <p className="text-sm leading-6 text-[#68708a]">
                  <span className="font-semibold text-[#30264a]">
                    This usually takes 2-3 minutes.
                  </span>{" "}
                  Please keep this page open.{" "}
                  InnovaAI is comparing the collected research with
                  your project context rather than simply generating
                  a generic summary.
                </p>
              </div>

            </div>
          </div>
        </main>
      </div>
    );
  }

  /*
   * ========================================================
   * ERROR
   * ========================================================
   */

  if (error) {
    return (
      <div className="min-h-screen bg-[#241044]">
        <Navbar />

        <main className="mx-auto max-w-5xl px-6 py-16">
          <div className="rounded-3xl bg-white p-10 text-center shadow-2xl">

            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-red-50 text-red-500">
              !
            </div>

            <h1 className="mt-5 text-2xl font-bold text-[#241044]">
              Research Intelligence
            </h1>

            <p className="mx-auto mt-4 max-w-xl text-sm leading-7 text-[#68708a]">
              {error}
            </p>

            <button
              onClick={generateGap}
              className="mt-6 rounded-xl bg-[#6d3df5] px-6 py-3 font-semibold text-white transition hover:bg-[#5930d0]"
            >
              Try Again
            </button>
          </div>
        </main>
      </div>
    );
  }

  if (!gap) {
    return null;
  }

  /*
   * ========================================================
   * RESEARCH INTELLIGENCE RESULT
   * ========================================================
   */

  return (
    <div className="min-h-screen bg-[#241044]">
      <Navbar />

      <main className="mx-auto max-w-6xl px-6 py-12">

        {/* Header */}
        <section className="mb-10">
          <p className="text-sm font-semibold uppercase tracking-[0.2em] text-purple-300">
            Research Analysis
          </p>

          <h1 className="mt-3 text-4xl font-bold tracking-tight text-white md:text-5xl">
            Research Intelligence
          </h1>

          <p className="mt-4 max-w-3xl text-lg leading-8 text-purple-100">
            From existing research to a clear research direction for
            your project.
          </p>

          <button
            onClick={() => {
              generateGap();
            }}
            className="mt-5 rounded-xl border border-white/30 px-5 py-2 text-sm font-semibold text-white transition hover:bg-white/10"
          >
            Regenerate analysis (about 3 min)
          </button>
        </section>

        {/* ==================================================
            RESEARCH LANDSCAPE
        ================================================== */}

        <section className="rounded-3xl bg-white p-7 shadow-2xl md:p-9">
          <div className="mb-6">
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#7652e8]">
              Research Landscape
            </p>

            <h2 className="mt-2 text-2xl font-bold text-[#241044]">
              What does the collected research actually cover?
            </h2>
          </div>

          <div className="overflow-hidden rounded-2xl border border-[#e7e3f4]">
            <div className="grid grid-cols-3 bg-[#f7f5fc] px-5 py-4 text-xs font-bold uppercase tracking-wide text-[#747a91]">
              <span>Research Area</span>
              <span>Evidence</span>
              <span>Coverage</span>
            </div>

            {landscape.length === 0 && (
              <div className="border-t border-[#eeeaf7] px-5 py-4 text-sm text-[#68708a]">
                No topic-level coverage breakdown was generated. Review the evidence summaries below for the collected research.
              </div>
            )}

            {landscape.map((row) => (
              <div
                key={row.area}
                className="grid grid-cols-3 border-t border-[#eeeaf7] px-5 py-4 text-sm"
              >
                <span className="font-semibold text-[#3d4258]">
                  {row.area}
                </span>

                <span className="font-semibold text-[#7652e8]">
                  {row.count > 0
                    ? "●".repeat(Math.min(row.count, 5))
                    : "—"}{" "}
                  <span className="text-xs font-normal text-[#8a8fa3]">
                    ({row.count}/{row.total})
                  </span>
                </span>

                <span className="text-[#68708a]">
                  {row.coverage}
                </span>
              </div>
            ))}
          </div>

          <p className="mt-4 text-xs text-[#8a8fa3]">
            Counts show how many of the retrieved resources mention each
            of your project topics. Absence here means "not found in the
            retrieved evidence", not "no research exists".
          </p>
        </section>

        {/* ==================================================
            STRONGEST EVIDENCE
        ================================================== */}

        <section className="mt-7 rounded-3xl bg-white p-7 shadow-2xl md:p-9">
          <div className="mb-7">
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#7652e8]">
              Evidence
            </p>

            <h2 className="mt-2 text-2xl font-bold text-[#241044]">
              Strongest Research Evidence
            </h2>

            <p className="mt-2 text-sm leading-7 text-[#68708a]">
              The collected research should show what existing work
              contributes and where it stops.
            </p>
          </div>

          <div className="space-y-5">
            <EvidenceCard
              number="01"
              title="Research evidence from the collected resources"
              description={gap.existing_research}
            />

            <EvidenceCard
              number="02"
              title="Recurring approaches"
              description={gap.common_approaches}
            />
          </div>
        </section>

        {/* ==================================================
            LIMITATIONS + MISSING AREAS
        ================================================== */}

        <section className="mt-7 grid gap-7 md:grid-cols-2">
          <InfoCard
            eyebrow="Evidence Review"
            title="Limitations"
            content={gap.limitations}
          />

          <InfoCard
            eyebrow="Evidence Review"
            title="Missing Areas"
            content={gap.missing_areas}
          />
        </section>

        {/* ==================================================
            RESEARCH GAP
        ================================================== */}

        <section className="mt-7 rounded-3xl bg-gradient-to-br from-[#6d3df5] to-[#43219a] p-8 text-white shadow-2xl md:p-10">
          <p className="text-xs font-bold uppercase tracking-[0.2em] text-purple-200">
            Research Gap
          </p>

          <h2 className="mt-3 text-3xl font-bold">
            What remains unresolved?
          </h2>

          <div className="mt-7 rounded-2xl border border-white/20 bg-white/10 p-6 backdrop-blur-sm">
            <p className="text-lg leading-9 text-white">
              {gap.research_gap}
            </p>
          </div>

          <div className="mt-6">
            <p className="text-sm font-semibold text-purple-200">
              Evidence direction
            </p>

            <p className="mt-2 text-sm leading-7 text-purple-100">
              This gap should be interpreted against the supplied
              research evidence rather than as a claim that no related
              research exists.
            </p>
          </div>
        </section>

        {/* ==================================================
            CONTRIBUTION
        ================================================== */}

        <section className="mt-7 rounded-3xl bg-white p-7 shadow-2xl md:p-9">
          <div className="mb-7">
            <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#7652e8]">
              Contribution
            </p>

            <h2 className="mt-2 text-2xl font-bold text-[#241044]">
              What can this project contribute?
            </h2>

            <p className="mt-2 text-sm leading-7 text-[#68708a]">
              Potential capabilities that directly respond to the
              identified research gap.
            </p>
          </div>

          {renderList(gap.opportunities)}
        </section>

        {/* ==================================================
            NEXT STEPS
        ================================================== */}

        <section className="mt-7 rounded-3xl bg-white p-7 shadow-2xl md:p-9">
          <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#7652e8]">
            Next Steps
          </p>

          <h2 className="mt-2 text-2xl font-bold text-[#241044]">
            Continue with your project
          </h2>

          <p className="mt-2 text-sm leading-7 text-[#68708a]">
            The research findings and identified gap are ready. Continue to the
            dedicated modules below for your literature review, roadmap, and
            implementation planning.
          </p>

          <div className="mt-6 flex flex-wrap gap-3">
            <a href={`/projects/${projectId}/research-roadmap`} className="rounded-full bg-[#6d3df5] px-6 py-3 text-sm font-semibold text-white hover:bg-[#5b2fe0]">
              Open Research Roadmap →
            </a>
            <a href={`/projects/${projectId}/literature-review`} className="rounded-full bg-[#6d3df5] px-6 py-3 text-sm font-semibold text-white hover:bg-[#5b2fe0]">
              Write Literature Review →
            </a>
            <a href={`/projects/${projectId}/assistant`} className="rounded-full bg-[#6d3df5] px-6 py-3 text-sm font-semibold text-white hover:bg-[#5b2fe0]">
              Ask AI Assistant →
            </a>
            <a href={`/projects/${projectId}/development`} className="rounded-full bg-[#6d3df5] px-6 py-3 text-sm font-semibold text-white hover:bg-[#5b2fe0]">
              Project Development →
            </a>
            <a href={`/projects/${projectId}/progress`} className="rounded-full bg-[#6d3df5] px-6 py-3 text-sm font-semibold text-white hover:bg-[#5b2fe0]">
              Track Progress →
            </a>
            <a href={`/projects/${projectId}/report`} className="rounded-full bg-[#6d3df5] px-6 py-3 text-sm font-semibold text-white hover:bg-[#5b2fe0]">
              Generate Report →
            </a>
          </div>
        </section>

      </main>
    </div>
  );
}


/* =========================================================
   EVIDENCE CARD
========================================================= */

function EvidenceCard({ number, title, description }) {
  return (
    <div className="rounded-2xl border border-[#e7e3f4] bg-[#faf9fd] p-6">
      <div className="flex gap-5">

        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-[#eee9ff] text-sm font-bold text-[#6d3df5]">
          {number}
        </div>

        <div>
          <h3 className="text-lg font-bold text-[#30264a]">
            {title}
          </h3>

          <p className="mt-3 text-sm leading-7 text-[#68708a]">
            {description || "No evidence summary available."}
          </p>
        </div>

      </div>
    </div>
  );
}


/* =========================================================
   INFO CARD
========================================================= */

function InfoCard({ eyebrow, title, content }) {
  return (
    <div className="rounded-3xl bg-white p-7 shadow-2xl">
      <p className="text-xs font-bold uppercase tracking-[0.18em] text-[#7652e8]">
        {eyebrow}
      </p>

      <h2 className="mt-2 text-2xl font-bold text-[#241044]">
        {title}
      </h2>

      <p className="mt-5 text-sm leading-8 text-[#68708a]">
        {content || "No information available."}
      </p>
    </div>
  );
}


/* =========================================================
   ANALYSIS STEP
========================================================= */

function AnalysisStep({
  status,
  title,
  description,
}) {
  const isComplete = status === "complete";
  const isActive = status === "active";

  return (
    <div
      className={`flex items-center gap-4 rounded-2xl border px-5 py-4 transition-all duration-500 ${
        isActive
          ? "border-[#d9ceff] bg-[#f7f4ff] shadow-sm"
          : "border-[#eeeaf7] bg-white"
      }`}
    >
      {/* Status icon */}
      <div
        className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-xl ${
          isComplete
            ? "bg-[#6d3df5] text-white"
            : isActive
            ? "bg-[#eee9ff] text-[#6d3df5]"
            : "bg-[#f1eff7] text-[#a1a5b5]"
        }`}
      >
        {isComplete ? (
          <span className="text-sm font-bold">
            ✓
          </span>
        ) : isActive ? (
          <span className="h-3 w-3 animate-pulse rounded-full bg-[#6d3df5]" />
        ) : (
          <span className="h-2 w-2 rounded-full bg-[#b4b7c4]" />
        )}
      </div>

      {/* Text */}
      <div className="min-w-0">
        <p
          className={`text-sm font-semibold ${
            isActive
              ? "text-[#5c31d6]"
              : isComplete
              ? "text-[#30264a]"
              : "text-[#85899c]"
          }`}
        >
          {title}
        </p>

        <p className="mt-1 text-xs leading-5 text-[#8a8fa3]">
          {description}
        </p>
      </div>

      {/* Active animation */}
      {isActive && (
        <div className="ml-auto shrink-0">
          <div className="flex gap-1">
            <span className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#6d3df5]" />

            <span
              className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#6d3df5]"
              style={{ animationDelay: "150ms" }}
            />

            <span
              className="h-1.5 w-1.5 animate-bounce rounded-full bg-[#6d3df5]"
              style={{ animationDelay: "300ms" }}
            />
          </div>
        </div>
      )}
    </div>
  );
}

export default ResearchGap;
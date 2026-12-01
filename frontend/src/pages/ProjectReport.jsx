import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import { getProjectReport } from "../services/api";
import { formatIEEE, copyText } from "../utils/citations";

function buildMarkdown(data) {
  const { project, analysis, intelligence, papers, progress } = data;
  const lines = [`# ${project.title}`, ""];

  if (project.description) {
    lines.push("## Project Description", project.description, "");
  }

  if (analysis) {
    lines.push("## Problem and Objectives");
    lines.push(analysis.problem_statement || "Not available", "");

    if (analysis.domain) lines.push(`**Domain:** ${analysis.domain}`, "");

    if (analysis.objectives?.length) {
      lines.push("**Objectives:**");
      analysis.objectives.forEach((item) => lines.push(`- ${item}`));
      lines.push("");
    }
  }

  if (intelligence) {
    lines.push(
      "## Research Summary",
      intelligence.gap_summary || intelligence.existing_research || "Research summary unavailable.",
      "",
      "## Research Gap",
      intelligence.research_gap || "Not available",
      "",
      "### Proposed Contribution"
    );

    (intelligence.opportunities || []).forEach((item) => lines.push(`- ${item}`));

    lines.push(
      "",
      "## Implementation Overview",
      `**Proposed Approach:** ${intelligence.proposed_approach || "Not available"}`,
      "",
      `**Technology:** ${intelligence.technology || "Not available"}`,
      "",
      `**Evaluation:** ${intelligence.evaluation || "Not available"}`,
      ""
    );
  } else {
    lines.push("## Research Summary", "Research Intelligence has not been generated yet.", "");
  }

  if (papers.length) {
    lines.push("## References");
    papers.forEach((paper, index) =>
      lines.push(formatIEEE(paper, index + 1))
    );
    lines.push("");
  }

  if (progress) {
    lines.push(`## Progress (${progress.overall_percent}% complete)`);
    progress.phases.forEach((phase) =>
      lines.push(`- ${phase.name}: ${phase.done}/${phase.total} (${phase.percent}%)`)
    );
    lines.push("");
  }

  return lines.join("\n");
}

function Section({ title, children }) {
  return (
    <section className="mt-8">
      <h2 className="border-b border-[#eeeaf7] pb-2 text-xl font-bold text-[#2b2145]">
        {title}
      </h2>
      <div className="mt-3 space-y-3 leading-7 text-[#3d4258]">
        {children}
      </div>
    </section>
  );
}

function Labeled({ label, text }) {
  return (
    <p>
      <b className="text-[#2b2145]">{label}:</b> {text || "Not available"}
    </p>
  );
}

export default function ProjectReport() {
  const { projectId } = useParams();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");

  useEffect(() => {
    async function load() {
      try {
        const result = await getProjectReport(projectId);

        if (!result.success) {
          throw new Error(result.message || "Failed to load report.");
        }

        setData(result);
      } catch (err) {
        console.error(err);
        setError(err.message || "Something went wrong.");
      } finally {
        setLoading(false);
      }
    }

    load();
  }, [projectId]);

  function flash(text) {
    setMessage(text);
    setTimeout(() => setMessage(""), 2000);
  }

  async function copyReport() {
    const ok = await copyText(buildMarkdown(data));
    flash(ok ? "Copied!" : "Copy failed");
  }

  function downloadReport() {
    const blob = new Blob([buildMarkdown(data)], {
      type: "text/markdown;charset=utf-8",
    });
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");

    link.href = url;
    link.download = `InnovaAI-report-project-${projectId}.md`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  }

  const intelligence = data?.intelligence;

  return (
    <div className="min-h-screen bg-[#241044] print:bg-white">
      <div className="print:hidden">
        <Navbar />
      </div>

      <div className="mx-auto max-w-4xl px-6 py-10">
        <div className="mb-6 flex flex-wrap items-center gap-3 print:hidden">
          <h1 className="mr-auto text-3xl font-bold text-white">
            Project Report
          </h1>

          {data && (
            <>
              <button
                onClick={() => window.print()}
                className="rounded-full bg-[#6d3df5] px-5 py-2 text-sm font-semibold text-white hover:bg-[#5b2fe0]"
              >
                Print / Save as PDF
              </button>
              <button
                onClick={downloadReport}
                className="rounded-full bg-white/15 px-5 py-2 text-sm font-semibold text-white hover:bg-white/25"
              >
                Download (.md)
              </button>
              <button
                onClick={copyReport}
                className="rounded-full bg-white/15 px-5 py-2 text-sm font-semibold text-white hover:bg-white/25"
              >
                {message || "Copy text"}
              </button>
            </>
          )}
        </div>

        {loading && <p className="text-white">Loading...</p>}

        {error && (
          <div className="rounded-2xl bg-red-100 p-4 text-red-700">
            {error}
          </div>
        )}

        {data && (
          <article className="rounded-3xl bg-white p-8 print:rounded-none print:p-0">
            <h1 className="text-3xl font-bold text-[#2b2145]">
              {data.project.title}
            </h1>

            {data.project.description && (
              <p className="mt-3 leading-7 text-[#3d4258]">
                {data.project.description}
              </p>
            )}

            {data.analysis && (
              <Section title="Problem and Objectives">
                <p>{data.analysis.problem_statement}</p>

                {data.analysis.domain && (
                  <Labeled label="Domain" text={data.analysis.domain} />
                )}

                {data.analysis.objectives?.length > 0 && (
                  <ul className="list-disc pl-6">
                    {data.analysis.objectives.map((item, index) => (
                      <li key={index}>{item}</li>
                    ))}
                  </ul>
                )}
              </Section>
            )}

            {intelligence ? (
              <>
                <Section title="Research Summary">
                  <p>
                    {intelligence.gap_summary || intelligence.existing_research ||
                      "Research summary is not available."}
                  </p>
                </Section>

                <Section title="Research Gap and Contribution">
                  <p>{intelligence.research_gap}</p>
                  {intelligence.opportunities?.length > 0 && (
                    <>
                      <b className="block text-[#2b2145]">
                        Proposed contribution
                      </b>
                      <ul className="list-disc pl-6">
                        {intelligence.opportunities.map((item, index) => (
                          <li key={index}>{item}</li>
                        ))}
                      </ul>
                    </>
                  )}
                </Section>

                <Section title="Implementation Overview">
                  <Labeled
                    label="Proposed approach"
                    text={intelligence.proposed_approach}
                  />
                  <Labeled label="Technology" text={intelligence.technology} />
                  <Labeled label="Evaluation" text={intelligence.evaluation} />
                </Section>
              </>
            ) : (
              <Section title="Research Summary">
                <p className="text-[#68708a]">
                  Research Intelligence has not been generated for this project yet.
                </p>
              </Section>
            )}

            {data.papers.length > 0 && (
              <Section title="References">
                <ul className="space-y-2 text-sm">
                  {data.papers.map((paper, index) => (
                    <li key={paper.id} className="break-words">
                      {formatIEEE(paper, index + 1)}
                    </li>
                  ))}
                </ul>
              </Section>
            )}

            {data.progress && (
              <Section
                title={`Progress (${data.progress.overall_percent}% complete)`}
              >
                <ul className="list-disc pl-6">
                  {data.progress.phases.map((phase) => (
                    <li key={phase.name}>
                      {phase.name}: {phase.done}/{phase.total} ({phase.percent}%)
                    </li>
                  ))}
                </ul>
              </Section>
            )}

            <p className="mt-8 text-xs text-[#8a8fa3]">
              Generated by InnovaAI. AI-written parts are drafts; check them
              against the original papers.
            </p>
          </article>
        )}
      </div>
    </div>
  );
}

import { useState } from "react";
import { useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import { generateLiteratureReview } from "../services/api";
import { formatIEEE, copyText } from "../utils/citations";

const SECTIONS = [
  ["Introduction", "introduction"],
  ["Approaches in Existing Research", "approaches"],
  ["Findings and Limitations", "findings_limitations"],
  ["Conclusion", "conclusion"],
];

export default function LiteratureReview() {
  const { projectId } = useParams();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState("");

  async function generate() {
    try {
      setLoading(true);
      setError("");

      const result = await generateLiteratureReview(projectId);

      if (!result.success) {
        throw new Error(
          result.message || "Failed to generate literature review."
        );
      }

      setData(result);
    } catch (err) {
      console.error(err);
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  async function copyReview() {
    const body = SECTIONS.map(
      ([title, key]) => `${title}\n${data.review[key]}`
    ).join("\n\n");

    const references = data.papers
      .map((paper, index) => formatIEEE(paper, index + 1))
      .join("\n");

    const ok = await copyText(`${body}\n\nReferences\n${references}`);

    setCopied(ok ? "Copied!" : "Copy failed");
    setTimeout(() => setCopied(""), 2000);
  }

  return (
    <div className="min-h-screen bg-[#241044]">
      <Navbar />

      <div className="mx-auto max-w-5xl px-6 py-10">
        <h1 className="text-3xl font-bold text-white">
          Literature Review
        </h1>

        <p className="mt-2 text-white/70">
          A focused academic summary of the papers you saved for this project.
        </p>

        <div className="mt-6 flex flex-wrap items-center gap-4">
          <button
            onClick={generate}
            disabled={loading}
            className="rounded-full bg-[#6d3df5] px-6 py-3 text-sm font-semibold text-white hover:bg-[#5b2fe0] disabled:opacity-60"
          >
            {loading
              ? "Writing review... (about 2 minutes)"
              : data
              ? "Generate again"
              : "Generate Literature Review"}
          </button>

          {data && (
            <button
              onClick={copyReview}
              className="rounded-full bg-white/15 px-6 py-3 text-sm font-semibold text-white hover:bg-white/25"
            >
              {copied || "Copy review + references"}
            </button>
          )}
        </div>

        {error && (
          <div className="mt-6 rounded-2xl bg-red-100 p-6 text-red-700">
            {error}
          </div>
        )}

        {data && (
          <div className="mt-8 space-y-5">
            {SECTIONS.map(([title, key]) => (
              <div key={key} className="rounded-3xl bg-white p-6">
                <h2 className="text-lg font-bold text-[#2b2145]">
                  {title}
                </h2>
                <p className="mt-2 leading-7 text-[#3d4258]">
                  {data.review[key]}
                </p>
              </div>
            ))}

            <div className="rounded-3xl bg-white p-6">
              <h2 className="text-lg font-bold text-[#2b2145]">
                References (IEEE)
              </h2>

              <ul className="mt-2 space-y-2 text-sm leading-6 text-[#3d4258]">
                {data.papers.map((paper, index) => (
                  <li key={paper.id} className="break-words">
                    {formatIEEE(paper, index + 1)}
                  </li>
                ))}
              </ul>
            </div>

            <p className="text-sm text-white/60">
              This is an AI-written draft. Check every statement against the
              original papers before using it in your report.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

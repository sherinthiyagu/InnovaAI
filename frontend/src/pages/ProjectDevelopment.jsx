import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
import {
  getDevelopmentPlan,
  importDevelopmentPlan,
} from "../services/api";

export default function ProjectDevelopment() {
  const { projectId } = useParams();

  const [plan, setPlan] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [importing, setImporting] = useState(false);
  const [message, setMessage] = useState("");

  useEffect(() => {
    async function load() {
      try {
        const result = await getDevelopmentPlan(projectId);

        if (!result.success) {
          throw new Error(
            result.message || "Failed to load development plan."
          );
        }

        setPlan(result);
      } catch (err) {
        console.error(err);
        setError(err.message || "Something went wrong.");
      } finally {
        setLoading(false);
      }
    }

    load();
  }, [projectId]);

  async function addToProgress() {
    try {
      setImporting(true);
      setError("");
      setMessage("");

      const result = await importDevelopmentPlan(projectId);

      if (!result.success) {
        throw new Error(result.message || "Could not add tasks.");
      }

      setMessage(
        result.added > 0
          ? `Added ${result.added} tasks to your progress tracker.`
          : "These tasks are already in your progress tracker."
      );
    } catch (err) {
      console.error(err);
      setError(err.message || "Something went wrong.");
    } finally {
      setImporting(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#241044]">
      <Navbar />

      <div className="mx-auto max-w-5xl px-6 py-10">
        <h1 className="text-3xl font-bold text-white">
          Project Development Plan
        </h1>

        {plan && (
          <p className="mt-2 text-white/70">{plan.project_title}</p>
        )}

        {loading && <p className="mt-6 text-white">Loading...</p>}

        {error && (
          <div className="mt-6 rounded-2xl bg-red-100 p-5 text-red-700">
            {error}
            <div className="mt-3">
              <a
                href={`/projects/${projectId}/research-gap`}
                className="font-semibold underline"
              >
                Go to Research Intelligence
              </a>
            </div>
          </div>
        )}

        {plan && (
          <>
            <div className="mt-6 rounded-3xl bg-white p-6">
              <h2 className="text-lg font-bold text-[#2b2145]">
                Implementation Tasks
              </h2>
              <p className="mt-2 leading-7 text-[#3d4258]">
                The proposed approach has been separated into practical build
                stages. Add these stages to your progress tracker when you are
                ready to begin implementation.
              </p>
            </div>

            <div className="mt-5 rounded-3xl bg-white p-6">
              <h2 className="text-lg font-bold text-[#2b2145]">
                Build stages
              </h2>

              {plan.stages.length === 0 ? (
                <p className="mt-2 text-[#68708a]">
                  No stages could be read from your roadmap.
                </p>
              ) : (
                <div className="mt-3 space-y-3">
                  {plan.stages.map((stage, index) => (
                    <div
                      key={index}
                      className="flex gap-3 rounded-2xl bg-[#f3f0fb] p-4 text-[#3d4258]"
                    >
                      <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full bg-[#6d3df5] text-sm font-bold text-white">
                        {index + 1}
                      </span>
                      <span className="leading-7">{stage}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <p className="text-sm text-white/70">
              Review the proposed technologies and evaluation plan in the
              <a
                href={`/projects/${projectId}/research-roadmap`}
                className="ml-1 font-semibold underline"
              >
                Research Roadmap
              </a>.
            </p>

            <div className="mt-6 flex flex-wrap items-center gap-4">
              <button
                onClick={addToProgress}
                disabled={importing}
                className="rounded-full bg-[#6d3df5] px-6 py-3 text-sm font-semibold text-white hover:bg-[#5b2fe0] disabled:opacity-60"
              >
                {importing
                  ? "Adding..."
                  : "Add this plan to Progress tracker"}
              </button>

              <a
                href={`/projects/${projectId}/progress`}
                className="rounded-full bg-white/15 px-6 py-3 text-sm font-semibold text-white hover:bg-white/25"
              >
                Open Progress tracker →
              </a>

              {message && (
                <span className="text-sm font-semibold text-pink-200">
                  {message}
                </span>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  );
}

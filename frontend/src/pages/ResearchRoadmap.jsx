import { useEffect, useState } from "react";
import { useParams } from "react-router-dom";
import Navbar from "../components/Navbar";
const API_URL = "http://127.0.0.1:8000";

export default function ResearchRoadmap() {
  const { projectId } = useParams();

  const [roadmap, setRoadmap] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    loadRoadmap();
  }, [projectId]);

  async function loadRoadmap() {
    try {
      setLoading(true);
      setError("");

      const token = sessionStorage.getItem("access_token");

      const response = await fetch(
        `${API_URL}/projects/${projectId}/research-gap`,
        { headers: { Authorization: `Bearer ${token}` } }
      );

      if (response.status === 404) {
        throw new Error(
          "No roadmap yet. Run Research Intelligence for this project first."
        );
      }

      const data = await response.json();

      if (!response.ok || !data.success) {
        throw new Error(data.detail || "Failed to load research roadmap.");
      }

      setRoadmap({
        proposed_approach: data.gap.proposed_approach,
        technology: data.gap.technology,
        evaluation: data.gap.evaluation,
      });
    } catch (err) {
      console.error(err);
      setError(err.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#241044]">
      <Navbar />

      <div className="mx-auto max-w-5xl px-6 py-10">
        <h1 className="text-3xl font-bold text-white">
          Research Roadmap
        </h1>

        <p className="mt-2 text-white/70">
          The practical direction for turning your research findings into a project.
        </p>

        {loading && (
          <div className="mt-8 rounded-2xl bg-white p-6">
            <p>Loading research roadmap...</p>
          </div>
        )}

        {error && (
          <div className="mt-8 rounded-2xl bg-red-100 p-6 text-red-700">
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

        {roadmap && (
          <div className="mt-8 space-y-5">
            <RoadmapSection
              title="1. Proposed Approach"
              content={roadmap.proposed_approach}
            />

            <RoadmapSection
              title="2. Technology"
              content={roadmap.technology}
            />

            <RoadmapSection
              title="3. Evaluation Plan"
              content={roadmap.evaluation}
            />

            <div className="flex flex-wrap gap-3">
              <a
                href={`/projects/${projectId}/development`}
                className="rounded-full bg-[#6d3df5] px-6 py-3 text-sm font-semibold text-white hover:bg-[#5b2fe0]"
              >
                Open Project Development →
              </a>
              <a
                href={`/projects/${projectId}/research-gap`}
                className="rounded-full bg-white/15 px-6 py-3 text-sm font-semibold text-white hover:bg-white/25"
              >
                Back to Research Intelligence
              </a>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function RoadmapSection({ title, content }) {
  return (
    <div className="rounded-2xl bg-white p-6 shadow-lg">
      <h2 className="text-xl font-semibold text-[#241044]">
        {title}
      </h2>

      <p className="mt-3 whitespace-pre-line leading-7 text-gray-700">
        {content}
      </p>
    </div>
  );
}
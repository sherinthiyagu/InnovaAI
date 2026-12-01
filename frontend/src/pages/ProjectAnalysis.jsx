import { useEffect, useState } from "react";
import { useNavigate, useParams, Link } from "react-router-dom";
import { getProjectAnalysis } from "../services/api";
import Navbar from "../components/Navbar";

function ProjectAnalysis() {
  const { projectId } = useParams();
  const navigate = useNavigate();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    async function loadAnalysis() {
      try {
        const response = await getProjectAnalysis(projectId);

        if (response.success) {
          setData(response);
        } else {
          setError(
            response.message || "Unable to load project analysis."
          );
        }
      } catch (err) {
        setError("Unable to load project analysis.");
      } finally {
        setLoading(false);
      }
    }

    loadAnalysis();
  }, [projectId]);

  if (loading) {
    return (
      <main className="min-h-screen bg-[#241044] text-white">
        <Navbar />

        <section className="mx-auto flex min-h-[75vh] max-w-4xl items-center justify-center px-6">
          <div className="text-center">
            <div className="mx-auto mb-6 h-14 w-14 animate-spin rounded-full border-4 border-white/20 border-t-cyan-300" />

            <h1 className="text-3xl font-black">
              Preparing your project analysis
            </h1>

            <p className="mt-3 text-white/60">
              InnovaAI is loading the intelligence behind your idea...
            </p>
          </div>
        </section>
      </main>
    );
  }

  if (error) {
    return (
      <main className="min-h-screen bg-[#241044] text-white">
        <Navbar />

        <section className="mx-auto flex min-h-[75vh] max-w-3xl items-center justify-center px-6">
          <div className="w-full rounded-[2rem] border border-red-300/20 bg-white/10 p-10 text-center backdrop-blur-xl">
            <div className="mx-auto mb-5 flex h-14 w-14 items-center justify-center rounded-2xl bg-red-500/20 text-2xl">
              !
            </div>

            <h1 className="text-3xl font-black">
              Analysis unavailable
            </h1>

            <p className="mt-3 text-white/60">
              {error}
            </p>

            <Link
              to="/my-projects"
              className="mt-7 inline-flex rounded-xl bg-gradient-to-r from-pink-500 via-purple-500 to-cyan-400 px-6 py-3 text-sm font-black text-white"
            >
              Back to My Projects
            </Link>
          </div>
        </section>
      </main>
    );
  }

  const project = data.project;
  const analysis = data.analysis;

  const sections = [
    {
      title: "Core Topics",
      description:
        "The fundamental areas your project is built around.",
      items: analysis.core_topics,
      accent: "from-pink-500 to-purple-500",
    },
    {
      title: "Related Topics",
      description:
        "Supporting research areas connected to your project.",
      items: analysis.related_topics,
      accent: "from-purple-500 to-cyan-400",
    },
    {
      title: "Technologies",
      description:
        "Technologies and tools relevant to the proposed system.",
      items: analysis.technologies,
      accent: "from-cyan-400 to-blue-500",
    },
    {
      title: "Concepts",
      description:
        "Important technical concepts identified by InnovaAI.",
      items: analysis.concepts,
      accent: "from-orange-400 to-pink-500",
    },
  ];

  return (
    <main className="min-h-screen overflow-hidden bg-[#241044] text-slate-900">
      <Navbar />

      <section className="relative mx-auto max-w-7xl px-6 pb-24 pt-10 lg:px-8">
        <div className="pointer-events-none absolute -left-40 top-10 h-96 w-96 rounded-full bg-pink-500/20 blur-[130px]" />

        <div className="pointer-events-none absolute right-[-120px] top-32 h-[420px] w-[420px] rounded-full bg-cyan-400/20 blur-[140px]" />

        <div className="pointer-events-none absolute bottom-[-100px] left-1/3 h-96 w-96 rounded-full bg-orange-400/15 blur-[130px]" />

        <div className="relative">
          <div className="mb-10">
            <div className="mb-5 flex flex-wrap items-center gap-3">
              <span className="rounded-full border border-green-300/30 bg-green-400/10 px-4 py-2 text-xs font-black uppercase tracking-wider text-green-300">
                Analysis complete
              </span>

              <span className="rounded-full border border-white/10 bg-white/10 px-4 py-2 text-xs font-bold text-white/60">
              Project
              </span>
            </div>

            <h1 className="max-w-4xl text-4xl font-black tracking-tight text-white sm:text-5xl lg:text-6xl">
              {project.title}
            </h1>

            <p className="mt-5 max-w-3xl text-base font-medium leading-8 text-white/65 sm:text-lg">
              {project.description}
            </p>
          </div>

          <div className="grid gap-6 lg:grid-cols-[1.4fr_0.6fr]">
            <div className="relative overflow-hidden rounded-[2rem] border border-white/40 bg-gradient-to-br from-pink-200/80 via-white/80 to-cyan-200/80 p-[1px] shadow-2xl">
              <div className="absolute -left-24 -top-24 h-72 w-72 rounded-full bg-pink-400/30 blur-[100px]" />

              <div className="absolute -right-24 top-10 h-80 w-80 rounded-full bg-cyan-400/25 blur-[110px]" />

              <div className="relative rounded-[2rem] bg-white/75 p-8 backdrop-blur-2xl sm:p-10">
                <p className="text-xs font-black uppercase tracking-[0.2em] text-purple-600">
                  Project problem
                </p>

                <h2 className="mt-3 text-2xl font-black text-[#11152f]">
                  What are you trying to solve?
                </h2>

                <p className="mt-5 text-base font-semibold leading-8 text-[#515872]">
                  {analysis.problem_statement}
                </p>

                <div className="mt-8 h-px bg-slate-200" />

                <p className="mt-8 text-xs font-black uppercase tracking-[0.2em] text-cyan-600">
                  Domain
                </p>

                <p className="mt-2 text-xl font-black text-[#17152f]">
                  {analysis.domain}
                </p>
              </div>
            </div>

            <div className="relative overflow-hidden rounded-[2rem] border border-white/20 bg-white/10 p-8 text-white backdrop-blur-xl">
              <p className="text-xs font-black uppercase tracking-[0.2em] text-pink-300">
                AI direction
              </p>

              <h2 className="mt-3 text-2xl font-black">
                Your research starts here.
              </h2>

              <p className="mt-4 text-sm font-medium leading-7 text-white/60">
                InnovaAI has transformed your idea into research-ready
                concepts and search phrases.
              </p>

              <div className="mt-8 rounded-2xl border border-white/10 bg-black/10 p-5">
                <p className="text-xs font-black uppercase tracking-wider text-white/40">
                  Research phrases
                </p>

                <div className="mt-4 space-y-3">
                  {analysis.research_phrases.map((phrase) => (
                    <div
                      key={phrase}
                      className="rounded-xl bg-white/10 px-4 py-3 text-sm font-bold text-white/80"
                    >
                      {phrase}
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div className="mt-6 rounded-[2rem] border border-white/20 bg-white/10 p-8 backdrop-blur-xl sm:p-10">
            <div className="flex flex-col justify-between gap-5 sm:flex-row sm:items-end">
              <div>
                <p className="text-xs font-black uppercase tracking-[0.2em] text-orange-300">
                  Objectives
                </p>

                <h2 className="mt-2 text-2xl font-black text-white sm:text-3xl">
                  What the project aims to achieve
                </h2>
              </div>
            </div>

            <div className="mt-7 grid gap-4 md:grid-cols-2">
              {analysis.objectives.map((objective, index) => (
                <div
                  key={objective}
                  className="flex gap-4 rounded-2xl border border-white/10 bg-white/10 p-5"
                >
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-orange-400 to-pink-500 text-xs font-black text-white">
                    {String(index + 1).padStart(2, "0")}
                  </div>

                  <p className="text-sm font-bold leading-6 text-white/75">
                    {objective}
                  </p>
                </div>
              ))}
            </div>
          </div>

          <div className="mt-6 grid gap-6 md:grid-cols-2">
            {sections.map((section) => (
              <div
                key={section.title}
                className="relative overflow-hidden rounded-[2rem] border border-white/40 bg-gradient-to-br from-pink-200/70 via-white/80 to-cyan-200/70 p-[1px] shadow-xl"
              >
                <div
                  className={`absolute -right-16 -top-16 h-48 w-48 rounded-full bg-gradient-to-br ${section.accent} opacity-20 blur-[80px]`}
                />

                <div className="relative rounded-[2rem] bg-white/75 p-8 backdrop-blur-2xl">
                  <h2 className="text-2xl font-black text-[#11152f]">
                    {section.title}
                  </h2>

                  <p className="mt-2 text-sm font-medium leading-6 text-[#687087]">
                    {section.description}
                  </p>

                  <div className="mt-6 flex flex-wrap gap-3">
                    {section.items.map((item) => (
                      <span
                        key={item}
                        className="rounded-xl border border-slate-200 bg-white/70 px-4 py-3 text-sm font-bold text-[#343950]"
                      >
                        {item}
                      </span>
                    ))}
                  </div>
                </div>
              </div>
            ))}
          </div>

          <div className="mt-10 flex flex-col items-center justify-between gap-5 rounded-[2rem] border border-white/20 bg-white/10 p-7 backdrop-blur-xl sm:flex-row">
            <div>
              <p className="text-lg font-black text-white">
                Ready to discover existing research?
              </p>

              <p className="mt-1 text-sm font-medium text-white/50">
                Use your AI-generated research phrases to explore the research ecosystem.
              </p>
            </div>

            <button
              type="button"
              onClick={() =>
                navigate(`/projects/${projectId}/research`)
              }
              className="rounded-2xl bg-gradient-to-r from-pink-500 via-purple-500 to-cyan-400 px-7 py-3.5 text-sm font-black text-white shadow-lg shadow-purple-500/20 transition hover:-translate-y-0.5 hover:shadow-xl"
            >
              Explore Research →
            </button>
          </div>
        </div>
      </section>
    </main>
  );
}

export default ProjectAnalysis;
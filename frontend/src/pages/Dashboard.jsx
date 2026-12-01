import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Navbar from "../components/Navbar";
import { getDashboardStats } from "../services/api";

function Dashboard() {
  const [stats, setStats] = useState([
    {
      label: "My Projects",
      value: "0",
      accent: "from-purple-500 to-fuchsia-500",
    },
    {
      label: "Saved Research",
      value: "0",
      accent: "from-orange-400 to-pink-500",
    },
  ]);

  useEffect(() => {
    async function loadDashboardStats() {
      try {
        const response = await getDashboardStats();

        if (response.success) {
          setStats([
            {
              label: "My Projects",
              value: response.my_projects,
              accent: "from-purple-500 to-fuchsia-500",
            },
            {
              label: "Saved Research",
              value: response.saved_research,
              accent: "from-orange-400 to-pink-500",
            },
          ]);
        }
      } catch (error) {
        console.error("Failed to load dashboard stats:", error);
      }
    }

    loadDashboardStats();
  }, []);

  return (
    <main className="min-h-screen overflow-hidden bg-[#241044] text-slate-900">
      <Navbar />

      <section className="relative mx-auto max-w-7xl px-6 pb-24 pt-12 lg:px-8">
        <div className="pointer-events-none absolute -left-32 top-0 h-80 w-80 rounded-full bg-pink-500/20 blur-[120px]" />

        <div className="pointer-events-none absolute right-0 top-20 h-96 w-96 rounded-full bg-cyan-400/15 blur-[140px]" />

        <div className="relative">

          {/* Header */}
          <div className="mb-10">
            <p className="mb-3 text-sm font-black uppercase tracking-[0.2em] text-pink-300">
              Research workspace
            </p>

            <h1 className="text-4xl font-black tracking-tight text-white sm:text-5xl">
              Welcome back to{" "}
              <span className="innova-gradient-text">InnovaAI</span>
            </h1>

            <p className="mt-4 max-w-2xl text-base font-medium leading-7 text-white/70 sm:text-lg">
              Turn your research idea into structured knowledge, discover
              relevant work, and find opportunities to innovate.
            </p>
          </div>

          {/* Dashboard Stats */}
          <div className="mb-10 grid gap-5 md:grid-cols-2">
            {stats.map((stat) => {
              const card = (
                <div className="relative overflow-hidden rounded-3xl border border-white/40 bg-white/70 p-6 shadow-2xl backdrop-blur-2xl transition duration-300 hover:-translate-y-1 hover:bg-white/80">
                  <div
                    className={`absolute -right-10 -top-10 h-32 w-32 rounded-full bg-gradient-to-br ${stat.accent} opacity-20 blur-3xl`}
                  />

                  <div className="relative">
                    <p className="text-sm font-bold text-slate-500">
                      {stat.label}
                    </p>

                    <p className="mt-3 text-4xl font-black text-[#17152f]">
                      {stat.value}
                    </p>
                  </div>
                </div>
              );

              if (stat.label === "My Projects") {
                return (
                  <Link
                    key={stat.label}
                    to="/my-projects"
                    className="block"
                  >
                    {card}
                  </Link>
                );
              }

              if (stat.label === "Saved Research") {
                return (
                  <Link
                    key={stat.label}
                    to="/saved-research"
                    className="block"
                  >
                    {card}
                  </Link>
                );
              }

              return null;
            })}
          </div>

          {/* Create Project */}
          <div className="relative mb-10 overflow-hidden rounded-[2rem] border border-white/40 bg-gradient-to-br from-pink-100/80 via-white/75 to-cyan-100/80 p-[1px] shadow-2xl">
            <div className="absolute -left-24 -top-24 h-72 w-72 rounded-full bg-pink-400/30 blur-[100px]" />

            <div className="absolute -right-24 top-10 h-80 w-80 rounded-full bg-cyan-400/30 blur-[110px]" />

            <div className="absolute bottom-[-120px] left-1/3 h-80 w-80 rounded-full bg-orange-300/25 blur-[110px]" />

            <div className="relative rounded-[2rem] bg-white/65 p-8 backdrop-blur-2xl sm:p-12">
              <div className="max-w-3xl">
                <div className="mb-5 inline-flex h-12 w-12 items-center justify-center rounded-2xl bg-gradient-to-br from-pink-500 via-purple-500 to-cyan-400 shadow-lg">
                  <div className="relative h-6 w-6">
                    <span className="absolute left-1/2 top-0 h-1.5 w-1.5 -translate-x-1/2 rounded-full bg-white" />

                    <span className="absolute bottom-0 left-0 h-1.5 w-1.5 rounded-full bg-white" />

                    <span className="absolute bottom-0 right-0 h-1.5 w-1.5 rounded-full bg-white" />

                    <span className="absolute left-1/2 top-1/2 h-2 w-2 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white" />

                    <span className="absolute left-[5px] top-[6px] h-px w-3 rotate-45 bg-white" />

                    <span className="absolute right-[5px] top-[6px] h-px w-3 -rotate-45 bg-white" />

                    <span className="absolute bottom-[6px] left-[5px] h-px w-3 -rotate-45 bg-white" />

                    <span className="absolute bottom-[6px] right-[5px] h-px w-3 rotate-45 bg-white" />
                  </div>
                </div>

                <p className="text-sm font-black uppercase tracking-[0.2em] text-purple-600">
                  Start your research
                </p>

                <h2 className="mt-3 text-3xl font-black tracking-tight text-[#11152f] sm:text-4xl">
                  Have an idea?
                  <br />

                  <span className="innova-gradient-text">
                    Let's turn it into innovation.
                  </span>
                </h2>

                <p className="mt-5 max-w-2xl text-base font-medium leading-7 text-[#4d536f]">
                  Create a project and let InnovaAI analyze your idea, identify
                  key topics, and build the foundation for intelligent research.
                </p>

                <Link
                  to="/submit-project"
                  className="mt-8 inline-flex items-center rounded-2xl bg-gradient-to-r from-pink-500 via-purple-500 to-cyan-400 px-7 py-4 text-sm font-black text-white shadow-xl transition duration-300 hover:-translate-y-1 hover:shadow-2xl"
                >
                  Create your first project
                  <span className="ml-2 text-lg">
                    →
                  </span>
                </Link>
              </div>
            </div>
          </div>

          {/* Research Workflow */}
          <div>
            <div className="mb-6">
              <p className="text-sm font-black uppercase tracking-[0.2em] text-white/50">
                Research workflow
              </p>

              <h2 className="mt-2 text-2xl font-black text-white sm:text-3xl">
                From idea to innovation
              </h2>
            </div>

            <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
              {[
                ["01", "Create", "Start with your research idea."],
                ["02", "Analyze", "AI understands your project."],
                ["03", "Discover", "Explore research across sources."],
                ["04", "Innovate", "Find gaps and new opportunities."],
              ].map(([number, title, description]) => (
                <div
                  key={number}
                  className="rounded-3xl border border-white/30 bg-white/65 p-6 shadow-xl backdrop-blur-xl transition duration-300 hover:-translate-y-1 hover:bg-white/80"
                >
                  <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-pink-500 via-purple-500 to-cyan-400 text-xs font-black text-white shadow-lg">
                    {number}
                  </span>

                  <h3 className="mt-5 text-lg font-black text-[#17152f]">
                    {title}
                  </h3>

                  <p className="mt-2 text-sm font-medium leading-6 text-[#5a6078]">
                    {description}
                  </p>
                </div>
              ))}
            </div>
          </div>

        </div>
      </section>
    </main>
  );
}

export default Dashboard;
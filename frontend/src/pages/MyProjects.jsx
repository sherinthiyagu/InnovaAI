import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Navbar from "../components/Navbar";
import { getProjects } from "../services/api";

function MyProjects() {
  const [projects, setProjects] = useState([]);
  const [message, setMessage] = useState("");

  useEffect(() => {
    async function loadProjects() {
      try {
        const response = await getProjects();

        if (response.success) {
          setProjects(response.projects || []);
        } else {
          setMessage("Unable to load projects.");
        }
      } catch (error) {
        console.error("Failed to load projects:", error);
        setMessage("Unable to connect to the server.");
      }
    }

    loadProjects();
  }, []);

  return (
    <main className="min-h-screen bg-[#241044] text-slate-900">
      <Navbar />

      <section className="mx-auto max-w-7xl px-6 py-12 lg:px-8">
        {/* Page Header */}
        <div className="mb-10">
        <p className="text-sm font-black uppercase tracking-[0.2em] text-pink-300">
  Research workspace
</p>

          <h1 className="mt-3 text-4xl font-black tracking-tight text-white sm:text-5xl">
            My Projects
          </h1>

          <p className="mt-4 max-w-2xl text-base font-medium leading-7 text-white/70 sm:text-lg">
  Continue working on your research projects and explore their
  AI-generated analysis.
</p>
        </div>

        {/* Error / Empty State */}
        {message && (
          <div className="rounded-3xl border border-red-300/30 bg-red-500/10 p-6 text-red-200">
            {message}
          </div>
        )}

        {!message && projects.length === 0 && (
          <div className="rounded-3xl border border-white/60 bg-white p-10 text-center shadow-2xl">
            <h2 className="text-2xl font-black text-[#17152f]">
  No projects yet
</h2>

            <p className="mt-3 text-white/70">
  You haven't submitted any projects yet.
</p>
            <Link
              to="/submit-project"
              className="mt-6 inline-flex rounded-2xl bg-gradient-to-r from-pink-500 via-purple-500 to-cyan-400 px-6 py-3 text-sm font-black text-white shadow-xl"
            >
              Create Project →
            </Link>
          </div>
        )}

        {/* Project Cards */}
        {projects.length > 0 && (
          <div className="grid gap-6 md:grid-cols-2 lg:grid-cols-3">
            {projects.map((project, index) => (
              <Link
              key={project.id}
              to={`/projects/${project.id}/analysis`}
              className="group block rounded-3xl border border-white/40 bg-white/70 p-6 shadow-2xl backdrop-blur-2xl transition duration-300 hover:-translate-y-1 hover:bg-white/80"            >
              {/* Project Number + Status */}
              <div className="flex items-center justify-between">
                <span className="text-xs font-black uppercase tracking-widest text-purple-600">
                Project #{projects.length - index}
                </span>
            
                <span className="rounded-full bg-slate-100 px-3 py-1 text-xs font-bold text-slate-600">
                  {project.status || "Unknown"}
                </span>
              </div>
            
              {/* Project Title */}
              <h2 className="mt-5 text-xl font-black leading-7 text-[#17152f]">
                {project.title}
              </h2>
            
              {/* Description */}
              <p className="mt-4 line-clamp-3 text-sm font-medium leading-6 text-[#5a6078]">
                {project.description || "No description provided."}
              </p>
            
              {/* Open Project */}
              <div className="mt-6 flex items-center justify-between border-t border-slate-200 pt-5">
                <span className="text-sm font-bold text-slate-600">
                  Open project
                </span>
            
                <span className="text-lg font-black text-purple-600 transition duration-300 group-hover:translate-x-1">
                  →
                </span>
              </div>
            </Link>
            ))}
          </div>
        )}
      </section>
    </main>
  );
}

export default MyProjects;
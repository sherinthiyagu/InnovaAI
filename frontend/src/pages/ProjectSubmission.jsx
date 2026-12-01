import { useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  createProject,
  getProjectStatus,
} from "../services/api";
import Navbar from "../components/Navbar";

function ProjectSubmission() {
  const navigate = useNavigate();

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e) {
    e.preventDefault();

    if (title.trim() === "") {
      setMessage("Please enter a project title.");
      setMessageType("error");
      return;
    }

    setLoading(true);
    setMessage("");

    try {
      const response = await createProject(
        title.trim(),
        description.trim()
      );

     if (response.success) {
  setMessage("Project created. InnovaAI is analyzing your idea...");
  setMessageType("success");

  setTitle("");
  setDescription("");

  const projectId = response.project?.id;

  if (!projectId) {
    setMessage("Project created, but project ID was not returned.");
    setMessageType("error");
    return;
  }

  let attempts = 0;
  const maxAttempts = 60;

  const checkStatus = async () => {
    try {
      const statusResponse = await getProjectStatus(projectId);

      if (statusResponse.status === "completed") {
        navigate(`/projects/${projectId}/analysis`);
        return;
      }

      if (statusResponse.status === "failed") {
        setMessage("Project analysis failed. Please try again.");
        setMessageType("error");
        return;
      }

      attempts += 1;

      if (attempts < maxAttempts) {
        setTimeout(checkStatus, 3000);
      } else {
        setMessage(
          "Analysis is taking longer than expected. You can check your project later."
        );
        setMessageType("error");
      }
    } catch (error) {
      setMessage("Unable to check project analysis status.");
      setMessageType("error");
    }
  };

  setTimeout(checkStatus, 2000);
}else {
        setMessage(response.message || "Something went wrong.");
        setMessageType("error");
      }
    } catch (error) {
      setMessage("Unable to submit project.");
      setMessageType("error");
    } finally {
      setLoading(false);
    }
  }

  return (
    <main className="min-h-screen overflow-hidden bg-[#241044] text-slate-900">
      <Navbar />

      <section className="relative mx-auto max-w-7xl px-6 pb-24 pt-10 lg:px-8">
        <div className="pointer-events-none absolute -left-32 top-10 h-96 w-96 rounded-full bg-pink-500/20 blur-[130px]" />
        <div className="pointer-events-none absolute right-[-120px] top-20 h-[420px] w-[420px] rounded-full bg-cyan-400/20 blur-[140px]" />
        <div className="pointer-events-none absolute bottom-[-100px] left-1/3 h-96 w-96 rounded-full bg-orange-400/15 blur-[130px]" />

        <div className="relative mx-auto max-w-4xl">
          <div className="mb-10 text-center">
            <p className="mb-4 text-sm font-black uppercase tracking-[0.2em] text-pink-300">
              Start your research
            </p>

            <h1 className="text-4xl font-black tracking-tight text-white sm:text-5xl">
              Submit your{" "}
              <span className="innova-gradient-text">project idea</span>
            </h1>

            <p className="mx-auto mt-5 max-w-2xl text-base font-medium leading-7 text-white/70 sm:text-lg">
              Give InnovaAI your idea. We'll turn it into a structured research
              foundation and help you discover where the opportunity lies.
            </p>
          </div>

          <div className="relative overflow-hidden rounded-[2rem] border border-white/40 bg-gradient-to-br from-pink-200/80 via-white/80 to-cyan-200/80 p-[1px] shadow-2xl">
            <div className="absolute -left-24 -top-24 h-72 w-72 rounded-full bg-pink-400/35 blur-[100px]" />
            <div className="absolute -right-24 top-20 h-80 w-80 rounded-full bg-cyan-400/30 blur-[110px]" />
            <div className="absolute bottom-[-120px] left-1/3 h-80 w-80 rounded-full bg-orange-300/30 blur-[110px]" />
            <div className="absolute bottom-10 right-10 h-64 w-64 rounded-full bg-purple-400/25 blur-[100px]" />

            <div className="relative rounded-[2rem] bg-white/70 p-8 backdrop-blur-2xl sm:p-12">
              <div className="mb-8 flex items-start gap-4">
                <div className="flex h-12 w-12 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-pink-500 via-purple-500 to-cyan-400 shadow-lg">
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

                <div>
                  <h2 className="text-2xl font-black text-[#11152f]">
                    Tell us about your project
                  </h2>

                  <p className="mt-1 text-sm font-medium text-[#5a6078]">
                    Start simple. You can refine your research later.
                  </p>
                </div>
              </div>

              <form onSubmit={handleSubmit} className="space-y-6">
                <div>
                  <label className="mb-2 block text-sm font-black text-[#17152f]">
                    Project title
                  </label>

                  <input
                    type="text"
                    placeholder="e.g. AI-powered crop disease detection"
                    value={title}
                    onChange={(e) => setTitle(e.target.value)}
                    className="w-full rounded-2xl border border-slate-200 bg-white/80 px-5 py-4 text-sm font-semibold text-[#17152f] outline-none transition placeholder:text-slate-400 focus:border-purple-400 focus:ring-4 focus:ring-purple-500/10"
                  />
                </div>

                <div>
                  <div className="flex items-center justify-between">
                    <label className="mb-2 block text-sm font-black text-[#17152f]">
                      Project description
                    </label>

                    <span className="text-xs font-bold text-slate-400">
                      Optional
                    </span>
                  </div>

                  <textarea
                    rows="7"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Describe your idea, problem, target users, technology, or anything you already know..."
                    className="w-full resize-none rounded-2xl border border-slate-200 bg-white/80 px-5 py-4 text-sm font-semibold leading-7 text-[#17152f] outline-none transition placeholder:text-slate-400 focus:border-cyan-400 focus:ring-4 focus:ring-cyan-500/10"
                  />
                </div>

                {message && (
                  <div
                    className={`rounded-2xl border px-5 py-4 text-sm font-bold ${
                      messageType === "error"
                        ? "border-red-300 bg-red-50 text-red-700"
                        : "border-green-300 bg-green-50 text-green-700"
                    }`}
                  >
                    {message}
                  </div>
                )}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full rounded-2xl bg-gradient-to-r from-pink-500 via-purple-500 to-cyan-400 px-6 py-4 text-sm font-black text-white shadow-xl transition duration-300 hover:-translate-y-1 hover:shadow-2xl disabled:cursor-not-allowed disabled:opacity-60"
                >
                  {loading ? "Submitting..." : "Create project"}
                  {!loading && <span className="ml-2 text-lg">→</span>}
                </button>
              </form>

              <div className="mt-8 grid gap-4 sm:grid-cols-3">
                {[
                  ["01", "Your idea", "Start with what you know."],
                  ["02", "AI analysis", "InnovaAI structures it."],
                  ["03", "Research", "Discover what already exists."],
                ].map(([number, title, description]) => (
                  <div
                    key={number}
                    className="rounded-2xl border border-white/70 bg-white/45 p-4"
                  >
                    <span className="text-xs font-black text-purple-600">
                      {number}
                    </span>

                    <p className="mt-2 text-sm font-black text-[#17152f]">
                      {title}
                    </p>

                    <p className="mt-1 text-xs font-medium leading-5 text-[#687087]">
                      {description}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>

          <p className="mt-6 text-center text-xs font-medium text-white/45">
            Your project becomes the foundation for intelligent research.
          </p>
        </div>
      </section>
    </main>
  );
}

export default ProjectSubmission;
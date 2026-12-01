import Navbar from "../components/Navbar";
import Hero from "../components/Hero";

function Home() {
  const sources = [
    {
      name: "arXiv",
      description: "Research papers",
      color: "bg-indigo-500",
      text: "text-indigo-700",
      glow: "shadow-indigo-500/30",
      tint: "from-indigo-50/90",
    },
    {
      name: "Crossref",
      description: "Academic publications",
      color: "bg-blue-500",
      text: "text-blue-700",
      glow: "shadow-blue-500/30",
      tint: "from-blue-50/90",
    },
    {
      name: "DOAJ",
      description: "Open access journals",
      color: "bg-green-500",
      text: "text-green-700",
      glow: "shadow-green-500/30",
      tint: "from-green-50/90",
    },
    {
      name: "GitHub",
      description: "Open-source repositories",
      color: "bg-gray-500",
      text: "text-gray-700",
      glow: "shadow-gray-500/30",
      tint: "from-gray-50/90",
    },
    {
      name: "OpenAlex",
      description: "Global research graph",
      color: "bg-purple-500",
      text: "text-purple-700",
      glow: "shadow-purple-500/30",
      tint: "from-purple-50/90",
    },
    {
      name: "PubMed",
      description: "Scientific literature",
      color: "bg-red-500",
      text: "text-red-700",
      glow: "shadow-red-500/30",
      tint: "from-red-50/90",
    },
    {
      name: "Kaggle",
      description: "Datasets & notebooks",
      color: "bg-orange-500",
      text: "text-orange-700",
      glow: "shadow-orange-500/30",
      tint: "from-orange-50/90",
    },
    {
      name: "Hugging Face",
      description: "AI models & datasets",
      color: "bg-yellow-400",
      text: "text-yellow-700",
      glow: "shadow-yellow-400/30",
      tint: "from-yellow-50/90",
    },
    {
      name: "Zenodo",
      description: "Research repositories",
      color: "bg-cyan-500",
      text: "text-cyan-700",
      glow: "shadow-cyan-500/30",
      tint: "from-cyan-50/90",
    },
    {
      name: "OpenAIRE",
      description: "European research",
      color: "bg-pink-500",
      text: "text-pink-700",
      glow: "shadow-pink-500/30",
      tint: "from-pink-50/90",
    },
  ];

  return (
    <main
      className="min-h-screen overflow-hidden"
      style={{ backgroundColor: "#241044" }}
    >
      <Navbar />

      <section className="mx-auto max-w-7xl px-6 pb-20 pt-12 lg:px-8 lg:pt-20">
        <div className="relative overflow-hidden rounded-[2.5rem] bg-white shadow-2xl">
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_10%_25%,rgba(244,63,94,0.25),transparent_32%),radial-gradient(circle_at_90%_25%,rgba(6,182,212,0.25),transparent_32%),radial-gradient(circle_at_35%_100%,rgba(249,115,22,0.22),transparent_30%),radial-gradient(circle_at_70%_100%,rgba(168,85,247,0.22),transparent_30%)]" />
          <div className="relative">
            <Hero />
          </div>
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-6 pb-28 lg:px-8">
        <div className="mb-12 text-center">
          <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 px-5 py-2.5 text-sm font-semibold text-white backdrop-blur-xl">
            <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-green-400 shadow-lg shadow-green-400/50" />
            Connected research ecosystem
          </div>

          <h2 className="text-3xl font-black tracking-tight text-white sm:text-5xl">
            One idea.
            <span className="ml-2 bg-gradient-to-r from-purple-300 via-pink-300 to-cyan-300 bg-clip-text text-transparent">
              Multiple research worlds.
            </span>
          </h2>

          <p className="mx-auto mt-5 max-w-2xl text-base font-medium leading-7 text-white/75 sm:text-lg">
            InnovaAI connects academic publications, datasets, AI models,
            repositories and scientific literature in one intelligent
            workspace.
          </p>
        </div>

        <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
          {sources.map((source,index) => (
            <div
            key={source.name}
            className={`group relative overflow-hidden rounded-3xl border border-white/60 bg-gradient-to-br ${source.tint} via-white to-white p-6 shadow-xl backdrop-blur-xl transition duration-300 hover:-translate-y-2 ${source.glow} ${
              index === 8 ? "lg:col-start-2" : ""
            }`}
          >
              <div
                className={`absolute -right-10 -top-10 h-32 w-32 rounded-full ${source.color} opacity-10 blur-3xl`}
              />

              <div
                className={`relative mb-6 h-2 w-20 rounded-full ${source.color} shadow-lg`}
              />

              <div className="relative flex items-center justify-between gap-4">
                <div>
                  <h3 className={`text-lg font-black ${source.text}`}>
                    {source.name}
                  </h3>

                  <p className="mt-2 text-sm font-medium leading-6 text-slate-600">
                    {source.description}
                  </p>
                </div>

                <span
                  className={`h-12 w-12 shrink-0 rounded-2xl ${source.color} shadow-xl transition duration-300 group-hover:scale-110`}
                />
              </div>

              <div
                className={`relative mt-6 flex items-center gap-2 text-xs font-bold uppercase tracking-wider ${source.text}`}
              >
                <span className={`h-2 w-2 rounded-full ${source.color}`} />
                Research source
              </div>
            </div>
          ))}
        </div>
      </section>

      <section className="mx-auto max-w-7xl px-6 pb-32 lg:px-8">
        <div className="relative overflow-hidden rounded-[2rem] border border-white/50 bg-gradient-to-br from-cyan-50 via-white to-pink-50 p-8 shadow-2xl sm:p-12">
          <div className="absolute -right-24 -top-24 h-80 w-80 rounded-full bg-pink-400/20 blur-3xl" />
          <div className="absolute -bottom-24 -left-24 h-80 w-80 rounded-full bg-cyan-400/20 blur-3xl" />

          <div className="relative grid gap-10 lg:grid-cols-2 lg:items-center">
            <div>
              <p className="mb-4 text-sm font-black uppercase tracking-[0.2em] text-purple-700">
                From idea to innovation
              </p>

              <h2 className="text-3xl font-black tracking-tight text-slate-950 sm:text-5xl">
                Stop searching randomly.
                <br />
                <span className="bg-gradient-to-r from-purple-600 via-pink-500 to-orange-500 bg-clip-text text-transparent">
                  Start researching intelligently.
                </span>
              </h2>

              <p className="mt-6 max-w-xl text-base font-medium leading-7 text-slate-700 sm:text-lg">
                Let AI understand your project, discover relevant research,
                identify opportunities and help transform existing knowledge
                into something new.
              </p>
            </div>

            <div className="grid grid-cols-2 gap-4">
              {[
                ["01", "Understand", "bg-purple-500"],
                ["02", "Discover", "bg-cyan-500"],
                ["03", "Compare", "bg-orange-500"],
                ["04", "Innovate", "bg-pink-500"],
              ].map(([number, label, color]) => (
                <div
                  key={number}
                  className="rounded-3xl border border-white/70 bg-white/60 p-6 shadow-lg backdrop-blur-xl transition duration-300 hover:-translate-y-1 hover:bg-white/80"
                >
                  <span
                    className={`inline-flex h-10 w-10 items-center justify-center rounded-xl ${color} text-xs font-black text-white shadow-lg`}
                  >
                    {number}
                  </span>

                  <p className="mt-4 text-lg font-black text-slate-900">
                    {label}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <footer className="border-t border-white/15 px-6 py-8 lg:px-8">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-3 text-sm font-medium text-white/60 sm:flex-row">
          <p>© {new Date().getFullYear()} InnovaAI</p>
          <p>Intelligent research. Better innovation.</p>
        </div>
      </footer>
    </main>
  );
}

export default Home;
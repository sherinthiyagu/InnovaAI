function Hero() {
  return (
    <section className="innova-fade relative flex min-h-[620px] items-center justify-center overflow-hidden rounded-[2.5rem] border border-white/25 bg-white/10 px-6 py-20 text-center shadow-2xl backdrop-blur-xl sm:px-10 lg:min-h-[680px]">
      <div className="absolute left-[-8%] top-[5%] h-64 w-64 rounded-full bg-pink-500/30 blur-[100px]" />
      <div className="absolute right-[-5%] top-[10%] h-72 w-72 rounded-full bg-cyan-400/30 blur-[110px]" />
      <div className="absolute bottom-[-10%] left-[25%] h-72 w-72 rounded-full bg-orange-400/25 blur-[110px]" />
      <div className="absolute bottom-[5%] right-[20%] h-64 w-64 rounded-full bg-purple-500/25 blur-[100px]" />

      <div className="relative z-10 mx-auto max-w-5xl">
        <div className="mb-7 inline-flex items-center gap-3 rounded-full border border-white/30 bg-white/20 px-5 py-2.5 text-sm font-bold text-slate-900 shadow-lg backdrop-blur-xl">
          <span className="innova-dot" />
          AI-powered research intelligence
        </div>

        <h1 className="text-5xl font-black leading-[1.05] tracking-tight text-slate-950 sm:text-6xl lg:text-8xl">
          Turn research
          <br />
          into
          <span className="ml-3 innova-gradient-text">
            innovation.
          </span>
        </h1>

        <p className="mx-auto mt-7 max-w-3xl text-lg font-medium leading-8 text-slate-800 sm:text-xl">
          InnovaAI understands your project, discovers relevant research,
          connects knowledge across sources and helps you find where your
          next innovation can begin.
        </p>

        <div className="mt-10 flex flex-col items-center justify-center gap-4 sm:flex-row">
          <button className="rounded-2xl bg-slate-950 px-7 py-3.5 text-sm font-bold text-white shadow-xl transition duration-300 hover:-translate-y-1 hover:shadow-2xl">
            Start researching
          </button>

          <button className="rounded-2xl border border-white/40 bg-white/20 px-7 py-3.5 text-sm font-bold text-slate-900 backdrop-blur-xl transition duration-300 hover:-translate-y-1 hover:bg-white/30">
            Explore InnovaAI
          </button>
        </div>

        <div className="mt-12 flex flex-wrap items-center justify-center gap-3">
          {[
            ["10", "Research sources"],
            ["AI", "Project analysis"],
            ["50+", "Candidates ranked"],
            ["20", "Final insights"],
          ].map(([value, label]) => (
            <div
              key={label}
              className="rounded-2xl border border-white/30 bg-white/15 px-5 py-4 backdrop-blur-xl"
            >
              <div className="text-xl font-black text-slate-950">
                {value}
              </div>

              <div className="mt-1 text-xs font-semibold text-slate-700">
                {label}
              </div>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

export default Hero;
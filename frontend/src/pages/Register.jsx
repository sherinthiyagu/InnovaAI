import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import InputField from "../components/InputField";
import { register } from "../services/api";

function Register() {
  const navigate = useNavigate();

  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState("");

  async function handleSubmit(e) {
    e.preventDefault();

    if (name === "" || email === "" || password === "") {
      setMessage("Please fill in all fields.");
      setMessageType("error");
      return;
    }

    const response = await register(name, email, password);

    if (response.success) {
      setMessage("Account created successfully.");
      setMessageType("success");

      setTimeout(() => {
        navigate("/login");
      }, 1000);

      return;
    }

    setMessage(response.message);
    setMessageType("error");
  }

  return (
    <main className="relative min-h-screen overflow-hidden bg-[#241044] px-6 py-10">
      <div className="pointer-events-none absolute inset-0 overflow-hidden">
        <div className="absolute -left-32 -top-32 h-96 w-96 rounded-full bg-pink-500/25 blur-[130px]" />
        <div className="absolute right-[-100px] top-10 h-[420px] w-[420px] rounded-full bg-cyan-400/20 blur-[140px]" />
        <div className="absolute bottom-[-160px] left-1/4 h-[500px] w-[500px] rounded-full bg-orange-400/20 blur-[150px]" />
        <div className="absolute bottom-10 right-1/4 h-96 w-96 rounded-full bg-purple-500/25 blur-[130px]" />
      </div>

      <div className="relative z-10 flex min-h-[calc(100vh-5rem)] items-center justify-center">
        <div className="w-full max-w-xl">
          <Link
            to="/"
            className="mb-8 flex items-center justify-center gap-3"
          >
            <div className="relative flex h-14 w-14 items-center justify-center overflow-hidden rounded-2xl bg-gradient-to-br from-pink-500 via-purple-500 to-cyan-400 shadow-xl">
              <div className="relative h-7 w-7">
                <span className="absolute left-1/2 top-0 h-2 w-2 -translate-x-1/2 rounded-full bg-white" />
                <span className="absolute bottom-0 left-0 h-2 w-2 rounded-full bg-white" />
                <span className="absolute bottom-0 right-0 h-2 w-2 rounded-full bg-white" />
                <span className="absolute left-1/2 top-1/2 h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white" />
                <span className="absolute left-[7px] top-[8px] h-px w-3 rotate-45 bg-white" />
                <span className="absolute right-[7px] top-[8px] h-px w-3 -rotate-45 bg-white" />
                <span className="absolute left-[7px] bottom-[8px] h-px w-3 -rotate-45 bg-white" />
                <span className="absolute right-[7px] bottom-[8px] h-px w-3 rotate-45 bg-white" />
              </div>
            </div>

            <div className="text-left">
              <div className="text-3xl font-black tracking-tight text-white">
                Innova<span className="text-cyan-300">AI</span>
              </div>

              <div className="text-[10px] font-bold tracking-[0.28em] text-white/60">
                RESEARCH INTELLIGENCE
              </div>
            </div>
          </Link>

          <div className="relative overflow-hidden rounded-[2rem] border border-white/40 bg-gradient-to-br from-pink-200/70 via-white/70 to-cyan-200/70 p-[1px] shadow-2xl">
            <div className="absolute -left-24 -top-24 h-64 w-64 rounded-full bg-pink-400/50 blur-[90px]" />
            <div className="absolute -right-24 top-20 h-72 w-72 rounded-full bg-cyan-400/45 blur-[100px]" />
            <div className="absolute bottom-[-100px] left-1/3 h-72 w-72 rounded-full bg-orange-300/40 blur-[100px]" />
            <div className="absolute bottom-10 right-10 h-60 w-60 rounded-full bg-purple-300/40 blur-[90px]" />

            <div className="relative rounded-[2rem] bg-white/65 p-8 backdrop-blur-2xl sm:p-10">
              <div className="mb-8 text-center">
                <div className="mx-auto mb-5 flex h-16 w-16 items-center justify-center rounded-2xl bg-white/80 shadow-lg ring-1 ring-white">
                  <div className="relative h-9 w-9 rounded-xl bg-gradient-to-br from-pink-500 via-purple-500 to-cyan-400">
                    <span className="absolute left-1/2 top-1 h-2 w-2 -translate-x-1/2 rounded-full bg-white" />
                    <span className="absolute bottom-1 left-1 h-2 w-2 rounded-full bg-white" />
                    <span className="absolute bottom-1 right-1 h-2 w-2 rounded-full bg-white" />
                    <span className="absolute left-1/2 top-1/2 h-2.5 w-2.5 -translate-x-1/2 -translate-y-1/2 rounded-full bg-white" />
                    <span className="absolute left-[9px] top-[9px] h-px w-3 rotate-45 bg-white" />
                    <span className="absolute right-[9px] top-[9px] h-px w-3 -rotate-45 bg-white" />
                    <span className="absolute left-[9px] bottom-[9px] h-px w-3 -rotate-45 bg-white" />
                    <span className="absolute right-[9px] bottom-[9px] h-px w-3 rotate-45 bg-white" />
                  </div>
                </div>

                <h1 className="text-4xl font-black tracking-tight text-[#11152f]">
                  Create your account
                </h1>

                <p className="mt-3 text-sm font-medium text-[#4d536f]">
                  Start your intelligent research journey with InnovaAI
                </p>
              </div>

              <form onSubmit={handleSubmit} className="space-y-5">
                <div>
                  <label className="mb-2 block text-sm font-black text-[#171a32]">
                    Name
                  </label>

                  <InputField
                    type="text"
                    placeholder="Enter your name"
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm font-black text-[#171a32]">
                    Email
                  </label>

                  <InputField
                    type="email"
                    placeholder="Enter your email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                  />
                </div>

                <div>
                  <label className="mb-2 block text-sm font-black text-[#171a32]">
                    Password
                  </label>

                  <InputField
                    type="password"
                    placeholder="Create a password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                  />
                </div>

                {message && (
                  <div
                    className={`rounded-xl border px-4 py-3 text-sm font-bold ${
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
                  className="w-full rounded-xl bg-gradient-to-r from-pink-500 via-purple-500 to-cyan-400 px-5 py-4 font-black text-white shadow-xl transition duration-300 hover:-translate-y-1 hover:shadow-2xl"
                >
                  Create account <span className="ml-1">→</span>
                </button>
              </form>

              <div className="my-7 flex items-center gap-4">
                <div className="h-px flex-1 bg-[#11152f]/15" />

                <span className="text-xs font-black text-[#555b73]">
                  OR
                </span>

                <div className="h-px flex-1 bg-[#11152f]/15" />
              </div>

              <div className="rounded-2xl border border-white/60 bg-white/35 p-5 text-center">
                <p className="text-sm font-medium text-[#4d536f]">
                  Already have an account?
                </p>

                <Link
                  to="/login"
                  className="mt-2 inline-block font-black text-[#d6299b] transition hover:text-[#7c3aed]"
                >
                  Login →
                </Link>
              </div>
            </div>
          </div>

          <p className="mt-6 text-center text-xs font-medium text-white/50">
            Intelligent research. Better innovation.
          </p>
        </div>
      </div>
    </main>
  );
}

export default Register;
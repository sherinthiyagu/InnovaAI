
import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import Navbar from "../components/Navbar";
import { getProfile, logout } from "../services/api";

function Profile() {
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    async function loadProfile() {
      try {
        const data = await getProfile();

        if (data?.detail || data?.success === false) {
          throw new Error(
            data.detail || "Unable to load your profile."
          );
        }

        setProfile(data);
      } catch (err) {
        console.error("Failed to load profile:", err);
        setError("Unable to load your profile. Please try again.");
      } finally {
        setLoading(false);
      }
    }

    loadProfile();
  }, []);

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <main className="min-h-screen bg-[#241044] text-white">
      <Navbar />

      <section className="mx-auto max-w-4xl px-6 py-12">
        <div className="mb-10">
          <p className="text-sm font-black uppercase tracking-[0.2em] text-cyan-300">
            Account settings
          </p>

          <h1 className="mt-3 text-4xl font-black sm:text-5xl">
            My Profile
          </h1>

          <p className="mt-4 text-white/70">
            View your account information and manage your session.
          </p>
        </div>

        {loading && (
          <div className="rounded-3xl border border-white/10 bg-white/5 p-8 text-center">
            <p className="animate-pulse text-purple-200">
              Loading your profile...
            </p>
          </div>
        )}

        {!loading && error && (
          <div className="rounded-3xl border border-red-300/30 bg-red-500/10 p-6">
            <p className="font-semibold text-red-200">{error}</p>
            <button
              onClick={() => window.location.reload()}
              className="mt-4 rounded-xl bg-white/10 px-4 py-2 font-bold hover:bg-white/20"
            >
              Try Again
            </button>
          </div>
        )}

        {!loading && !error && profile && (
          <div className="overflow-hidden rounded-3xl border border-white/15 bg-white/10 shadow-2xl backdrop-blur-xl">
            <div className="bg-gradient-to-r from-purple-500/30 via-pink-500/20 to-cyan-500/30 p-8">
              <div className="flex items-center gap-5">
                <div className="flex h-20 w-20 items-center justify-center rounded-2xl bg-gradient-to-br from-purple-500 to-cyan-400 text-3xl font-black shadow-xl">
                  {(profile.name || profile.email || "U")
                    .charAt(0)
                    .toUpperCase()}
                </div>

                <div>
                  <h2 className="text-2xl font-black">
                    {profile.name || "InnovaAI User"}
                  </h2>
                  <p className="mt-1 break-all text-white/70">
                    {profile.email || "Email unavailable"}
                  </p>
                </div>
              </div>
            </div>

            <div className="space-y-5 p-8">
              <div className="rounded-2xl border border-white/10 bg-black/10 p-5">
                <p className="text-xs font-bold uppercase tracking-widest text-purple-300">
                  Full Name
                </p>
                <p className="mt-2 font-semibold">
                  {profile.name || "Not provided"}
                </p>
              </div>

              <div className="rounded-2xl border border-white/10 bg-black/10 p-5">
                <p className="text-xs font-bold uppercase tracking-widest text-cyan-300">
                  Email Address
                </p>
                <p className="mt-2 break-all font-semibold">
                  {profile.email || "Not provided"}
                </p>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-4 border-t border-white/10 pt-6">
                <p className="text-sm text-white/60">
                  Signed in to InnovaAI
                </p>

                <button
                  type="button"
                  onClick={handleLogout}
                  className="rounded-xl bg-gradient-to-r from-pink-500 to-purple-500 px-6 py-3 font-bold shadow-lg transition hover:-translate-y-0.5 hover:shadow-pink-500/20"
                >
                  Log Out
                </button>
              </div>
            </div>
          </div>
        )}
      </section>
    </main>
  );
}

export default Profile;

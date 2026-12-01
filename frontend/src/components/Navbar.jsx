import { Link, useNavigate } from "react-router-dom";
import { isLoggedIn, logout } from "../services/api";

function Navbar() {
  const navigate = useNavigate();
  const loggedIn = isLoggedIn();

  function handleLogout() {
    logout();
    navigate("/login");
  }

  return (
    <nav className="mx-auto flex max-w-7xl items-center justify-between px-6 py-6 lg:px-8">
      <Link
        to="/"
        className="text-2xl font-black tracking-tight text-white"
      >
        Innova<span className="text-cyan-300">AI</span>
      </Link>

      <div className="flex flex-wrap items-center justify-end gap-5 text-sm font-bold">
        <Link
          to="/"
          className="text-white transition hover:text-cyan-300"
        >
          Home
        </Link>

        {loggedIn ? (
          <>
            <Link
              to="/dashboard"
              className="text-white transition hover:text-cyan-300"
            >
              Dashboard
            </Link>

            <Link
              to="/submit-project"
              className="text-white transition hover:text-orange-300"
            >
              Submit Project
            </Link>

            <Link
              to="/my-projects"
              className="text-white transition hover:text-purple-300"
            >
              My Projects
            </Link>
            
            <Link
              to="/profile"
              className="text-white transition hover:text-pink-300"
            >
              Profile
            </Link>

            <button
              type="button"
              onClick={handleLogout}
              className="rounded-xl bg-white/15 px-4 py-2 text-white transition hover:bg-white/25"
            >
              Logout
            </button>
          </>
        ) : (
          <>
            <Link
              to="/login"
              className="text-white transition hover:text-cyan-300"
            >
              Login
            </Link>

            <Link
              to="/register"
              className="rounded-xl bg-gradient-to-r from-pink-500 via-purple-500 to-cyan-400 px-4 py-2 text-white shadow-lg transition hover:-translate-y-0.5"
            >
              Register
            </Link>
          </>
        )}
      </div>
    </nav>
  );
}

export default Navbar;
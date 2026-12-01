import { Routes, Route } from "react-router-dom";
import ProtectedRoute from "./components/ProtectedRoute";
import ProjectAnalysis from "./pages/ProjectAnalysis";
import Home from "./pages/Home";
import Login from "./pages/Login";
import Register from "./pages/Register";
import Dashboard from "./pages/Dashboard";
import InnovationLab from "./pages/InnovationLab";
import Profile from "./pages/Profile";
import Report from "./pages/Report";
import ProjectSubmission from "./pages/ProjectSubmission";
import MyProjects from "./pages/MyProjects";
import Research from "./pages/Research";
import SavedResearch from "./pages/SavedResearch";
import ResearchGap from "./pages/ResearchGap";
import ResearchRoadmap from "./pages/ResearchRoadmap";
import LiteratureReview from "./pages/LiteratureReview";
import AssistantChat from "./pages/AssistantChat";
import ProjectProgress from "./pages/ProjectProgress";
import ProjectDevelopment from "./pages/ProjectDevelopment";
import ProjectReport from "./pages/ProjectReport";

import GithubSearch from "./components/GithubSearch";
import ArxivSearch from "./components/ArxivSearch";

function Protected({ children }) {
  return <ProtectedRoute>{children}</ProtectedRoute>;
}

function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />

      <Route
        path="/dashboard"
        element={
          <Protected>
            <Dashboard />
          </Protected>
        }
      />

      <Route
        path="/innovation-lab"
        element={
          <Protected>
            <InnovationLab />
          </Protected>
        }
      />

      <Route
        path="/profile"
        element={
          <Protected>
            <Profile />
          </Protected>
        }
      />

      <Route
        path="/report"
        element={
          <Protected>
            <Report />
          </Protected>
        }
      />

      <Route
        path="/submit-project"
        element={
          <Protected>
            <ProjectSubmission />
          </Protected>
        }
      />

      <Route
        path="/my-projects"
        element={
          <Protected>
            <MyProjects />
          </Protected>
        }
      />

      <Route
      path="/saved-research"
      element={
      <Protected>
      <SavedResearch />
      </Protected>
    }
    />

      <Route
  path="/projects/:projectId/analysis"
  element={
    <Protected>
      <ProjectAnalysis />
    </Protected>
  }
/>

<Route
  path="/projects/:projectId/research"
  element={
    <Protected>
      <Research />
    </Protected>
  }
/>

<Route
  path="/projects/:projectId/research-gap"
  element={
    <Protected>
      <ResearchGap />
    </Protected>
  }
/>
      <Route
        path="/projects/:projectId/research-roadmap"
        element={
          <Protected>
            <ResearchRoadmap />
          </Protected>
        }
      />

      <Route
        path="/projects/:projectId/literature-review"
        element={
          <Protected>
            <LiteratureReview />
          </Protected>
        }
      />

      <Route
        path="/projects/:projectId/assistant"
        element={
          <Protected>
            <AssistantChat />
          </Protected>
        }
      />

      <Route
        path="/projects/:projectId/progress"
        element={
          <Protected>
            <ProjectProgress />
          </Protected>
        }
      />

      <Route
        path="/projects/:projectId/report"
        element={
          <Protected>
            <ProjectReport />
          </Protected>
        }
      />

      <Route
        path="/projects/:projectId/development"
        element={
          <Protected>
            <ProjectDevelopment />
          </Protected>
        }
      />

      <Route
        path="/arxiv-search"
        element={
          <Protected>
            <ArxivSearch />
          </Protected>
        }
      />

      <Route
        path="/github-search"
        element={
          <Protected>
            <GithubSearch />
          </Protected>
        }
      />
    </Routes>
  );
}

export default App;
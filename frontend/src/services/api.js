
const API_URL = "http://127.0.0.1:8000";

// Safely parse API responses
async function parseResponse(response) {
  let data = {};

  try {
    const text = await response.text();
    data = text ? JSON.parse(text) : {};
  } catch (error) {
    data = {};
  }

  if (!response.ok) {
    let message = "Something went wrong.";

    if (Array.isArray(data.detail)) {
      message = data.detail
        .map((error) => error.msg || "Invalid input.")
        .join(", ");
    } else if (typeof data.detail === "string") {
      message = data.detail;
    } else if (typeof data.message === "string") {
      message = data.message;
    } else {
      message = `Request failed (${response.status}).`;
    }

    return { success: false, message };
  }

  if (data === null || typeof data !== "object" || Array.isArray(data)) {
    return {
      success: true,
      data,
      message: "Operation successful.",
    };
  }

  return {
    success: true,
    ...data,
    message:
      typeof data.message === "string"
        ? data.message
        : "Operation successful.",
  };
}

export async function getHealth() {
  const response = await fetch(`${API_URL}/health`);
  return response.json();
}

export async function login(email, password) {
  const response = await fetch(`${API_URL}/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ email, password }),
  });

  return parseResponse(response);
}

export async function register(name, email, password) {
  const response = await fetch(`${API_URL}/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ name, email, password }),
  });

  return parseResponse(response);
}

export async function getProfile() {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(`${API_URL}/me`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  return response.json();
}

export function logout() {
  sessionStorage.removeItem("access_token");
}

export function isLoggedIn() {
  return sessionStorage.getItem("access_token") !== null;
}

export async function createProject(title, description) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(`${API_URL}/projects`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({ title, description }),
  });

  return response.json();
}

export async function getProjectStatus(projectId) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(`${API_URL}/projects/${projectId}/status`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  return parseResponse(response);
}

export async function getProjectAnalysis(projectId) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(`${API_URL}/projects/${projectId}/analysis`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  return parseResponse(response);
}

export async function runProjectResearch(projectId) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(`${API_URL}/projects/${projectId}/research`, {
    method: "POST",
    headers: { Authorization: `Bearer ${token}` },
  });

  return parseResponse(response);
}

export async function getProjectResearch(projectId) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(`${API_URL}/projects/${projectId}/research`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  return parseResponse(response);
}

export async function getProjects() {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(`${API_URL}/projects`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  return response.json();
}

export async function getDashboardStats() {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(`${API_URL}/dashboard/stats`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  return parseResponse(response);
}

export async function saveResearch(projectId, researchResultId) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(
    `${API_URL}/projects/${projectId}/research/${researchResultId}/save`,
    {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    }
  );

  return parseResponse(response);
}

export async function getSavedResearch(projectId) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(
    `${API_URL}/projects/${projectId}/research/saved`,
    {
      headers: { Authorization: `Bearer ${token}` },
    }
  );

  return parseResponse(response);
}

export async function generateResearchInsight(projectId, researchResultId) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(
    `${API_URL}/projects/${projectId}/research/${researchResultId}/insight`,
    {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    }
  );

  return parseResponse(response);
}

export async function getResearchInsight(projectId, researchResultId) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(
    `${API_URL}/projects/${projectId}/research/${researchResultId}/insight`,
    {
      headers: { Authorization: `Bearer ${token}` },
    }
  );

  return parseResponse(response);
}

export async function getAllSavedResearch() {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(`${API_URL}/saved-research`, {
    headers: { Authorization: `Bearer ${token}` },
  });

  return parseResponse(response);
}

export async function searchArxiv(query) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(
    `${API_URL}/arxiv-search?q=${encodeURIComponent(query)}`,
    {
      headers: { Authorization: `Bearer ${token}` },
    }
  );

  return response.json();
}

export async function searchGithub(query) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(
    `${API_URL}/github-search?q=${encodeURIComponent(query)}`,
    {
      headers: { Authorization: `Bearer ${token}` },
    }
  );

  return response.json();
}

export async function generateResearchRoadmap(projectId) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(
    `${API_URL}/projects/${projectId}/research-roadmap`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        Accept: "application/json",
      },
    }
  );

  return response.json();
}

export async function summarizeSavedResearch(savedId) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(
    `${API_URL}/saved-research/${savedId}/summary`,
    {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    }
  );

  return parseResponse(response);
}

export async function compareSavedResearch(savedIds) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(`${API_URL}/saved-research/compare`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ saved_ids: savedIds }),
  });

  return parseResponse(response);
}

export async function generateLiteratureReview(projectId) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(
    `${API_URL}/projects/${projectId}/literature-review`,
    {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
    }
  );

  return parseResponse(response);
}

export async function askResearchAssistant(projectId, question) {
  const token = sessionStorage.getItem("access_token");

  const response = await fetch(
    `${API_URL}/projects/${projectId}/assistant`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ question }),
    }
  );

  return parseResponse(response);
}

function authHeaders(json = false) {
  const token = sessionStorage.getItem("access_token");

  return json
    ? {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      }
    : { Authorization: `Bearer ${token}` };
}

export async function getProjectProgress(projectId) {
  const response = await fetch(
    `${API_URL}/projects/${projectId}/progress`,
    { headers: authHeaders() }
  );

  return parseResponse(response);
}

export async function addProjectTask(projectId, phase, title) {
  const response = await fetch(
    `${API_URL}/projects/${projectId}/progress/tasks`,
    {
      method: "POST",
      headers: authHeaders(true),
      body: JSON.stringify({ phase, title }),
    }
  );

  return parseResponse(response);
}

export async function setProjectTaskDone(projectId, taskId, done) {
  const response = await fetch(
    `${API_URL}/projects/${projectId}/progress/tasks/${taskId}`,
    {
      method: "PUT",
      headers: authHeaders(true),
      body: JSON.stringify({ done }),
    }
  );

  return parseResponse(response);
}

export async function deleteProjectTask(projectId, taskId) {
  const response = await fetch(
    `${API_URL}/projects/${projectId}/progress/tasks/${taskId}`,
    {
      method: "DELETE",
      headers: authHeaders(),
    }
  );

  return parseResponse(response);
}

export async function getProjectReport(projectId) {
  const response = await fetch(
    `${API_URL}/projects/${projectId}/report`,
    { headers: authHeaders() }
  );

  return parseResponse(response);
}

export async function getDevelopmentPlan(projectId) {
  const response = await fetch(
    `${API_URL}/projects/${projectId}/development`,
    { headers: authHeaders() }
  );

  return parseResponse(response);
}

export async function importDevelopmentPlan(projectId) {
  const response = await fetch(
    `${API_URL}/projects/${projectId}/development/import`,
    {
      method: "POST",
      headers: authHeaders(),
    }
  );

  return parseResponse(response);
}

// Load saved Research Intelligence
export async function getResearchGap(projectId) {
  const response = await fetch(
    `${API_URL}/projects/${projectId}/research-gap`,
    { headers: authHeaders() }
  );

  return parseResponse(response);
}

// Generate/update Research Intelligence
export async function generateResearchGap(projectId) {
  const response = await fetch(
    `${API_URL}/projects/${projectId}/research-gap`,
    {
      method: "POST",
      headers: authHeaders(true),
    }
  );

  return parseResponse(response);
}

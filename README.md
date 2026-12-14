# InnovaAI – AI-Powered Research & Innovation Platform

**One Platform. Multiple Research Sources. Easier Innovation.**

🌟 About the Project

InnovaAI is an AI-powered research and innovation platform developed with the goal of making students' academic and research work easier by bringing multiple research sources, APIs, and AI-powered tools together in one website.

When students plan a new academic or final-year project, one of their biggest challenges is finding out whether similar research or projects already exist. Usually, they have to visit multiple websites, search through different databases, and collect information separately.

InnovaAI aims to simplify this process by integrating multiple research APIs into a single platform.

Students can enter a research topic once, and the platform searches connected research sources such as **arXiv, PubMed, Crossref, and Zenodo** to retrieve relevant existing research papers and publications. The results are then presented together, allowing students to explore related work without switching between multiple websites.

In addition to research discovery, InnovaAI provides AI-powered capabilities to support research analysis, research activities, and project planning.

The main idea is simple: **Instead of students depending on multiple websites for different research activities, InnovaAI brings useful resources and tools together in one place.**

## 🎯 Project Objectives

- Integrate multiple research APIs into a single platform.
- Help students discover existing research papers and related work.
- Reduce the time spent searching across different research websites.
- Make it easier to explore and understand existing research.
- Provide AI-powered assistance for research-related activities.
- Support students in organizing research and planning projects.
- Create a centralized and user-friendly research environment.

## ✨ Key Features

### 1. Multi-Source Research Discovery

One of the core features of InnovaAI is its ability to search across multiple research platforms through API integration.

Connected research sources include:

- **arXiv** – Research papers covering fields such as computer science, mathematics, physics, and related disciplines.
- **PubMed** – Biomedical and life science research publications.
- **Crossref** – Scholarly publication metadata and research records.
- **Zenodo** – Research publications, datasets, software, and other research outputs.

Users can search for a research topic from one place instead of visiting each platform individually.

The platform retrieves relevant information from the connected sources and displays the available results together.

### 2. AI-Powered Research Analysis

Provides AI-assisted analysis of research-related information to help users explore topics and understand the information they collect.

### 3. Research Hub

A centralized space for accessing and organizing research-related activities and information.

### 4. Project Roadmap

Helps users organize project ideas and structure their project development process through roadmaps.

### 5. AI Integration with Ollama

Integrates locally running Ollama models to support AI-powered functionality within the application.

### 6. User Authentication

Provides user registration and login functionality for accessing the platform.

## 🔄 How InnovaAI Works

1. The student enters a research topic in the platform.
2. InnovaAI sends search requests to the connected research APIs.
3. The APIs return relevant research information.
4. The platform collects and presents the available results in one place.
5. Students can explore existing research and use the platform's additional AI-powered features to support their work.

This approach makes research discovery more convenient and reduces the need to switch between multiple research websites.

## 🖥️ Application Screenshots

The following screenshots showcase the different sections of InnovaAI.

### Dashboard

![Dashboard](docs/screenshots/dashboard.png)

### AI Analysis

![AI Analysis](docs/screenshots/analysis.png)

### Research Hub

![Research Hub](docs/screenshots/research-hub.png)

### Project Roadmap

![Project Roadmap](docs/screenshots/roadmap.png)

## 🛠️ Technologies Used

InnovaAI is developed using frontend and backend technologies, database management, API integration, and AI tools.

| Category | Technologies |
|----------|--------------|
| Frontend | React.js, Vite, JavaScript, CSS |
| Backend  | Python, FastAPI |
| Database | SQLite, SQLAlchemy |
| AI Integration | Ollama |
| Research API Integration | arXiv, PubMed, Crossref, Zenodo |
| API Communication | REST APIs |
| Development Tools | Visual Studio Code, Git, GitHub |

## 🏗️ Project Structure

```text
InnovaAI/
│
├── backend/
│   ├── main.py
│   ├── auth.py
│   ├── database.py
│   ├── models.py
│   ├── security.py
│   ├── services/
│   ├── requirements.txt
│   └── .env
│
├── frontend/
│   ├── public/
│   ├── src/
│   ├── package.json
│   ├── package-lock.json
│   └── vite.config.js
│
├── docs/
│   └── screenshots/
│       ├── dashboard.png
│       ├── analysis.png
│       ├── research-hub.png
│       └── roadmap.png
│
└── README.md
```

## ⚙️ Installation and Setup

Follow these steps to run InnovaAI on your local machine.

### Prerequisites

Make sure you have installed:

- Python
- Node.js and npm
- Git
- Ollama

### Step 1: Clone the Repository

Open your terminal and run:

```bash
git clone https://github.com/sherinthiyagu/InnovaAI.git
cd InnovaAI
```

### Step 2: Backend Setup

Navigate to the backend directory:

```bash
cd backend
```

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate the environment on Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Install the required Python dependencies:

```bash
pip install -r requirements.txt
```

Create a local `.env` file and configure the environment variables required by the application.

Start the FastAPI development server:

```bash
uvicorn main:app --reload
```

The backend server will start on its configured local address.

### Step 3: Frontend Setup

Open a new terminal and navigate to the frontend directory:

```bash
cd frontend
```

Install the required dependencies:

```bash
npm install
```

Start the Vite development server:

```bash
npm run dev
```

Open the local URL displayed in your terminal to access the application.

### Step 4: Ollama Configuration

Install Ollama and download the AI model required by the application.

Make sure Ollama is running and the model configuration matches the backend settings.

## 🔮 Future Enhancements

Some improvements that can be explored in future versions include:

- Integration with additional academic research databases.
- More advanced AI-powered research recommendations.
- Improved research paper comparison and analysis.
- Enhanced search filtering and sorting.
- Better research organization and management.
- Additional AI-powered academic assistance features.

## 🎓 Learning Outcomes

Developing InnovaAI provides practical experience in:

- Building a full-stack web application.
- Developing REST APIs using FastAPI.
- Integrating multiple external APIs.
- Working with academic research data.
- Managing application data using SQLite and SQLAlchemy.
- Building interactive user interfaces using React.
- Integrating locally hosted AI models using Ollama.
- Connecting frontend and backend components.

## 👩‍💻 Developed By

**Sherin A**

MCA Student | Computer Science Graduate

- GitHub: [sherinthiyagu](https://github.com/sherinthiyagu)
- LinkedIn: [Sherin A](https://www.linkedin.com/in/sherin22/)

---

**InnovaAI – Bringing Research Sources and AI Tools Together to Make Students' Work Easier.**

⭐ If you find this project interesting, feel free to explore the repository and give it a star!

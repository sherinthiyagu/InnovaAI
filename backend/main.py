import re
import json
from datetime import datetime

from fastapi.middleware.cors import CORSMiddleware
from fastapi import FastAPI, Depends, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field, field_validator, EmailStr, model_validator

from database import engine, Base, get_db
import models

from security import hash_password, verify_password
from auth import create_access_token, get_current_user

from services.project_analyzer import analyze_project

from services.source_search.arxiv_search import search_arxiv
from services.source_search.github_search import search_github
from services.source_search.semantic_scholar_search import search_semantic_scholar
from services.source_search.crossref_search import search_crossref
from services.source_search.doaj_search import search_doaj
from services.source_search.openalex_search import search_openalex
from services.source_search.pubmed_search import search_pubmed
from services.source_search.kaggle_search import search_kaggle
from services.source_search.huggingface_search import search_huggingface
from services.source_search.zenodo_search import search_zenodo
from services.source_search.openaire_search import search_openaire
from services.research_insight import generate_research_insight

from services.project_processing import process_project_analysis
from services.research_pipeline import run_research_pipeline


Base.metadata.create_all(bind=engine)


app = FastAPI()


app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "message": "Welcome to InnovaAI Backend 🚀"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy"
    }


class LoginRequest(BaseModel):

    email: EmailStr = Field(
        min_length=5,
        max_length=100
    )

    password: str

    @model_validator(mode="after")
    def normalize_email_domain(self):

        local_part, domain = str(
            self.email
        ).split("@", 1)

        self.email = (
            f"{local_part}@{domain.lower()}"
        )

        return self


@app.post("/login")
def login(
    data: LoginRequest,
    db=Depends(get_db)
):

    user = db.query(
        models.User
    ).filter(
        models.User.email == data.email
    ).first()

    if not user:

        return {
            "success": False,
            "message": "Invalid email or password."
        }

    if not verify_password(
        data.password,
        user.password
    ):

        return {
            "success": False,
            "message": "Invalid email or password."
        }

    access_token = create_access_token(
        user.id
    )

    return {
        "success": True,
        "message": f"Welcome {user.name}",
        "access_token": access_token,
        "token_type": "bearer"
    }


class RegisterRequest(BaseModel):

    name: str = Field(
        min_length=2,
        max_length=50
    )

    email: EmailStr = Field(
        min_length=5,
        max_length=100
    )

    password: str = Field(
        min_length=8,
        max_length=64
    )

    @model_validator(mode="after")
    def normalize_email_domain(self):

        local_part, domain = str(
            self.email
        ).split("@", 1)

        self.email = (
            f"{local_part}@{domain.lower()}"
        )

        return self

    @field_validator("password")
    @classmethod
    def validate_password(
        cls,
        password: str
    ) -> str:

        if not re.search(
            r"[A-Z]",
            password
        ):

            raise ValueError(
                "Password must contain at least one uppercase letter."
            )

        if not re.search(
            r"[a-z]",
            password
        ):

            raise ValueError(
                "Password must contain at least one lowercase letter."
            )

        if not re.search(
            r"[0-9]",
            password
        ):

            raise ValueError(
                "Password must contain at least one number."
            )

        if not re.search(
            r"[!@#$%^&*(),.?\":{}|<>_\-\\[\]/+=;']",
            password
        ):

            raise ValueError(
                "Password must contain at least one special character."
            )

        return password


@app.post("/register")
def register(
    data: RegisterRequest,
    db=Depends(get_db)
):

    existing_user = db.query(
        models.User
    ).filter(
        models.User.email == data.email
    ).first()

    if existing_user:

        return {
            "success": False,
            "message": "Email already registered."
        }

    new_user = models.User(
        name=data.name,
        email=data.email,
        password=hash_password(
            data.password
        )
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return {
        "success": True,
        "message": (
            f"Registration successful for {data.name}"
        )
    }


@app.get("/me")
def get_my_profile(
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    user = db.query(
        models.User
    ).filter(
        models.User.id == user_id
    ).first()

    if not user:

        raise HTTPException(
            status_code=404,
            detail="User not found."
        )

    return {
        "success": True,
        "id": user.id,
        "name": user.name,
        "email": user.email
    }


class ProjectCreate(BaseModel):

    title: str = Field(
        min_length=3,
        max_length=200
    )

    description: str = Field(
        default="",
        max_length=10000
    )


@app.post("/projects")
def create_project(
    data: ProjectCreate,
    background_tasks: BackgroundTasks,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    new_project = models.Project(
        user_id=user_id,
        title=data.title,
        description=data.description,
        status="analyzing"
    )

    db.add(new_project)
    db.commit()
    db.refresh(new_project)

    background_tasks.add_task(
        process_project_analysis,
        new_project.id,
        data.title,
        data.description
    )

    return {
        "success": True,
        "message": "Project submitted successfully.",
        "project": {
            "id": new_project.id,
            "title": new_project.title,
            "description": new_project.description,
            "status": new_project.status
        }
    }
    
@app.get("/projects")
def get_projects(
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    rows = db.query(
        models.Project,
        models.ProjectAnalysis
    ).outerjoin(
        models.ProjectAnalysis,
        models.ProjectAnalysis.project_id == models.Project.id
    ).filter(
        models.Project.user_id == user_id
    ).order_by(
        models.Project.id.desc()
    ).all()

    def parse_json(value):

        if not value:
            return []

        try:
            return json.loads(value)

        except (
            json.JSONDecodeError,
            TypeError
        ):
            return []

    projects = []

    for project, analysis in rows:

        project_data = {
            "id": project.id,
            "title": project.title,
            "description": project.description,
            "status": project.status,
            "analysis": None
        }

        if analysis:

            project_data["analysis"] = {
                "domain": analysis.domain,
                "problem_statement": analysis.problem_statement,
                "objectives": parse_json(
                    analysis.objectives
                ),
                "keywords": parse_json(
                    analysis.keywords
                ),
                "technologies": parse_json(
                    analysis.technologies
                ),
                "concepts": parse_json(
                    analysis.concepts
                ),
                "core_topics": parse_json(
                    analysis.core_topics
                ),
                "related_topics": parse_json(
                    analysis.related_topics
                ),
                "research_phrases": parse_json(
                    analysis.research_phrases
                )
            }

        projects.append(project_data)

    return {
        "success": True,
        "projects": projects
    }

@app.get("/dashboard/stats")
def get_dashboard_stats(
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    # Count user's projects
    project_count = db.query(
        models.Project
    ).filter(
        models.Project.user_id == user_id
    ).count()

    # Count research results belonging to user's projects
    research_count = db.query(
        models.ResearchResult
    ).join(
        models.Project,
        models.ResearchResult.project_id == models.Project.id
    ).filter(
        models.Project.user_id == user_id
    ).count()

    saved_research_count = (
    db.query(models.SavedResearch)
    .filter(
        models.SavedResearch.project_id.in_(
            db.query(models.Project.id).filter(
                models.Project.user_id == user_id
            )
        )
    )
    .count()
)

    return {
    "success": True,
    "my_projects": project_count,
    "research_results": research_count,
    "saved_research": saved_research_count
}
    
@app.get("/projects/{project_id}/status")
def project_status(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    return {
        "success": True,
        "project_id": project.id,
        "status": project.status
    }


@app.get("/projects/{project_id}/analysis")
def get_project_analysis(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    def parse_json(value):

        if not value:
            return []

        try:
            return json.loads(value)

        except (
            json.JSONDecodeError,
            TypeError
        ):
            return []

    return {
        "success": True,
        "project": {
            "id": project.id,
            "title": project.title,
            "description": project.description,
            "status": project.status
        },
        "analysis": {
            "domain": analysis.domain,
            "problem_statement": analysis.problem_statement,
            "objectives": parse_json(
                analysis.objectives
            ),
            "keywords": parse_json(
                analysis.keywords
            ),
            "technologies": parse_json(
                analysis.technologies
            ),
            "concepts": parse_json(
                analysis.concepts
            ),
            "core_topics": parse_json(
                analysis.core_topics
            ),
            "related_topics": parse_json(
                analysis.related_topics
            ),
            "research_phrases": parse_json(
                analysis.research_phrases
            )
        }
    }


@app.post("/projects/{project_id}/research")
def project_research(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    try:

        research_phrases = json.loads(
            analysis.research_phrases
        )

    except (
        json.JSONDecodeError,
        TypeError
    ):

        research_phrases = []

    if not research_phrases:

        raise HTTPException(
            status_code=404,
            detail="No research phrases available."
        )

    print(
        f"\nStarting master research pipeline for project {project.id}..."
    )

    pipeline_result = run_research_pipeline(
        research_phrases
    )

    if not isinstance(
        pipeline_result,
        dict
    ):

        pipeline_result = {
            "results": pipeline_result or [],
            "total_resources": len(
                pipeline_result or []
            )
        }

    results = pipeline_result.get(
        "results",
        []
    )

    total_resources = pipeline_result.get(
        "total_resources",
        len(results)
    )
    project.total_resources_analyzed = total_resources

    print(
        "\nFINAL MASTER RESULTS DEBUG:"
    )

    for index, result in enumerate(
        results[:20],
        1
    ):

        print(
            index,
            result.get("title"),
            "relevance_score=",
            result.get("relevance_score"),
            "global_semantic_score=",
            result.get("global_semantic_score"),
            "final_score=",
            result.get("global_final_score")
        )

    print(
        f"\nMASTER TOTAL RESOURCES ANALYZED: {total_resources}"
    )

    print(
        f"MASTER FINAL RESULT COUNT: {len(results)}"
    )

    def to_text(value):

        if value is None:
            return None

        if isinstance(
            value,
            (list, dict)
        ):

            return json.dumps(
                value,
                ensure_ascii=False
            )

        return str(value)

    def to_score(value):

        if value is None:
            return None

        try:

            return float(value)

        except (
            TypeError,
            ValueError
        ):

            return None

    last_run = (
        db.query(
            models.ResearchRun
        )
        .filter(
            models.ResearchRun.project_id == project.id
        )
        .order_by(
            models.ResearchRun.run_number.desc()
        )
        .first()
    )

    run_number = (
        last_run.run_number + 1
        if last_run
        else 1
    )

    research_run = models.ResearchRun(
        project_id=project.id,
        run_number=run_number,
        total_resources_analyzed=total_resources,
        total_results=min(
            len(results),
            20
        ),
        created_at=datetime.utcnow().isoformat()
    )

    db.add(
        research_run
    )

    db.flush()

    top_results = results[:20]

    saved_count = 0

    for result in top_results:

        score = to_score(
            result.get(
              "global_final_score"
    )
)

        if score is None:

            score = to_score(
                result.get(
                    "relevance_score"
                )
            )

        if score is None:

            score = to_score(
                result.get(
                    "final_score"
                )
            )

        research_result = models.ResearchResult(

            project_id=project.id,
            
            research_run_id=research_run.id,

            source=to_text(
                result.get("source")
            ) or "unknown",

            title=to_text(
                result.get("title")
            ) or "Untitled",

            description=to_text(
                result.get("description")
            ),

            url=to_text(
                result.get("url")
            ),

            authors=to_text(
                result.get("authors")
            ),

            published_date=to_text(
                result.get("published_date")
                or result.get("published")
                or result.get("year")
                or result.get("publication_date")
                or result.get("last_updated")
                or result.get("updated_at")
                or result.get("lastModified")
            ),

            external_id=to_text(
                result.get("external_id")
            ),

            doi=to_text(
                result.get("doi")
            ),

            research_phrase=to_text(
                result.get("research_phrase")
            ),

            relevance_score=score
        )

        db.add(
            research_result
        )

        saved_count += 1

    db.commit()

    print(
        f"\nTOP RESULTS SAVED: {saved_count}"
    )

    return {

    "success": True,

    "project_id": project.id,

    "research_run_id": research_run.id,

    "run_number": research_run.run_number,

    "research_phrases": research_phrases,

    "total_resources": total_resources,

    "selected_results": saved_count,

    "saved_results": saved_count,

    "total_results": saved_count

}

@app.get("/projects/{project_id}/research")
def get_project_research(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    latest_run = db.query(
        models.ResearchRun
    ).filter(
        models.ResearchRun.project_id == project.id
    ).order_by(
        models.ResearchRun.run_number.desc()
    ).first()

    results = []

    if latest_run:

        results = db.query(
            models.ResearchResult
        ).filter(
            models.ResearchResult.project_id == project.id,
            models.ResearchResult.research_run_id == latest_run.id
        ).order_by(
            models.ResearchResult.relevance_score.desc()
        ).limit(20).all()

        return {
        "success": True,
        "project_id": project.id,

        "research_run_id": (
            latest_run.id
            if latest_run
            else None
        ),

        "run_number": (
            latest_run.run_number
            if latest_run
            else None
        ),

        "total_resources": (
            project.total_resources_analyzed or 0
        ),

        "total_results": len(results),

        "results": [
            {
                "id": result.id,
                "source": result.source,
                "title": result.title,
                "description": result.description,
                "url": result.url,
                "authors": result.authors,
                "published_date": result.published_date,
                "external_id": result.external_id,
                "doi": result.doi,
                "research_phrase": result.research_phrase,
                "relevance_score": result.relevance_score
            }
            for result in results
        ]
    }
@app.post("/projects/{project_id}/research/{research_result_id}/save")
def save_research(
    project_id: int,
    research_result_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    # Verify the project belongs to the logged-in user
    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    # Verify the research result belongs to this project
    research = db.query(
        models.ResearchResult
    ).filter(
        models.ResearchResult.id == research_result_id,
        models.ResearchResult.project_id == project_id
    ).first()

    if not research:
        raise HTTPException(
            status_code=404,
            detail="Research result not found."
        )

    # Check if already saved
    existing = db.query(
        models.SavedResearch
    ).filter(
        models.SavedResearch.project_id == project_id,
        models.SavedResearch.research_result_id == research_result_id
    ).first()

    if existing:
        return {
            "success": True,
            "message": "Research already saved.",
            "saved": True
        }

    # Save research
    saved = models.SavedResearch(
        project_id=project_id,
        research_result_id=research_result_id
    )

    db.add(saved)
    db.commit()
    db.refresh(saved)

    return {
        "success": True,
        "message": "Research saved successfully.",
        "saved": True,
        "saved_id": saved.id
    }
    
@app.get("/projects/{project_id}/research/saved")
def get_saved_research(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    saved = db.query(
        models.SavedResearch
    ).filter(
        models.SavedResearch.project_id == project_id
    ).all()

    return {
        "success": True,
        "project_id": project_id,
        "saved_ids": [
            item.research_result_id
            for item in saved
        ]
    }

@app.get("/saved-research")
def get_all_saved_research(
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    saved = (
        db.query(
            models.SavedResearch,
            models.ResearchResult,
            models.Project
        )
        .join(
            models.ResearchResult,
            models.SavedResearch.research_result_id == models.ResearchResult.id
        )
        .join(
            models.Project,
            models.ResearchResult.project_id == models.Project.id
        )
        .filter(
            models.Project.user_id == user_id
        )
        .order_by(
            models.SavedResearch.id.desc()
        )
        .all()
    )

    return {
        "success": True,
        "saved_research": [
            {
                "id": saved_item.id,
                "research_result_id": result.id,
                "project_id": project.id,
                "project_title": project.title,
                "source": result.source,
                "title": result.title,
                "description": result.description,
                "url": result.url,
                "authors": result.authors,
                "published_date": result.published_date,
                "external_id": result.external_id,
                "doi": result.doi,
                "research_phrase": result.research_phrase,
                "relevance_score": result.relevance_score
            }
            for saved_item, result, project in saved
        ]
    }
    
@app.post("/projects/{project_id}/research/{research_result_id}/insight")
async def generate_research_result_insight(
    project_id: int,
    research_result_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    research_result = db.query(
        models.ResearchResult
    ).filter(
        models.ResearchResult.id == research_result_id,
        models.ResearchResult.project_id == project_id
    ).first()

    if not research_result:
        raise HTTPException(
            status_code=404,
            detail="Research result not found."
        )

    project_data = {
        "title": project.title,
        "description": project.description,
        "analysis": {
            "problem": getattr(project, "problem", ""),
            "objectives": getattr(project, "objectives", ""),
            "domain": getattr(project, "domain", ""),
            "core_topics": getattr(project, "core_topics", ""),
            "related_topics": getattr(project, "related_topics", ""),
            "technologies": getattr(project, "technologies", ""),
            "concepts": getattr(project, "concepts", ""),
            "research_phrases": getattr(
                project,
                "research_phrases",
                ""
            )
        }
    }

    resource_data = {
        "title": research_result.title,
        "description": getattr(
            research_result,
            "description",
            ""
        ),
        "source": getattr(
            research_result,
            "source",
            ""
        ),
        "url": getattr(
            research_result,
            "url",
            ""
        )
    }

    try:
        insight = await generate_research_insight(
            project_data,
            resource_data
        )

        existing_insight = db.query(
            models.ResearchInsight
        ).filter(
            models.ResearchInsight.project_id == project_id,
            models.ResearchInsight.research_result_id == research_result_id
        ).first()

        if existing_insight:
            existing_insight.relevance_score = insight.get(
                "relevance_score"
            )

            existing_insight.relevance_level = insight.get(
                "relevance_level"
            )

            existing_insight.why_useful = insight.get(
                "why_useful"
            )

            existing_insight.matches = json.dumps(
                insight.get("matches", [])
            )

            existing_insight.differences = json.dumps(
                insight.get("differences", [])
            )

            existing_insight.existing_approach = insight.get(
                "existing_approach"
            )

            existing_insight.limitations = json.dumps(
                insight.get("limitations", [])
            )

            existing_insight.innovation_opportunities = json.dumps(
                insight.get("innovation_opportunities", [])
            )

            existing_insight.created_at = (
                datetime.now().isoformat()
            )

        else:
            new_insight = models.ResearchInsight(
                project_id=project_id,
                research_result_id=research_result_id,
                relevance_score=insight.get(
                    "relevance_score"
                ),
                relevance_level=insight.get(
                    "relevance_level"
                ),
                why_useful=insight.get(
                    "why_useful"
                ),
                matches=json.dumps(
                    insight.get("matches", [])
                ),
                differences=json.dumps(
                    insight.get("differences", [])
                ),
                existing_approach=insight.get(
                    "existing_approach"
                ),
                limitations=json.dumps(
                    insight.get("limitations", [])
                ),
                innovation_opportunities=json.dumps(
                    insight.get("innovation_opportunities", [])
                ),
                created_at=datetime.now().isoformat()
            )

            db.add(new_insight)

        db.commit()

        return {
            "success": True,
            "project_id": project_id,
            "research_result_id": research_result_id,
            "insight": insight
        }

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to generate research insight: {str(e)}"
        )
        
@app.get("/projects/{project_id}/research/{research_result_id}/insight")
def get_research_result_insight(
    project_id: int,
    research_result_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    research_result = db.query(
        models.ResearchResult
    ).filter(
        models.ResearchResult.id == research_result_id,
        models.ResearchResult.project_id == project_id
    ).first()

    if not research_result:
        raise HTTPException(
            status_code=404,
            detail="Research result not found."
        )

    saved_insight = db.query(
        models.ResearchInsight
    ).filter(
        models.ResearchInsight.project_id == project_id,
        models.ResearchInsight.research_result_id == research_result_id
    ).first()

    if not saved_insight:
        return {
            "success": True,
            "exists": False,
            "insight": None
        }

    return {
        "success": True,
        "exists": True,
        "insight": {
            "relevance_score": saved_insight.relevance_score,
            "relevance_level": saved_insight.relevance_level,
            "why_useful": saved_insight.why_useful,
            "matches": json.loads(saved_insight.matches or "[]"),
            "differences": json.loads(
                saved_insight.differences or "[]"
            ),
            "existing_approach": saved_insight.existing_approach,
            "limitations": json.loads(
                saved_insight.limitations or "[]"
            ),
            "innovation_opportunities": json.loads(
                saved_insight.innovation_opportunities or "[]"
            )
        }
    }

def _tidy(text):
    """Fix small model glitches such as 'the: most' or 'real:real-time'."""

    if not isinstance(text, str):
        return text

    text = re.sub(
        r"\b(the|a|an|of|to|and|in|for|with)\s*:\s+(?=[a-z])",
        r"\1 ",
        text
    )

    return re.sub(r"\b([A-Za-z]+):\1\b", r"\1", text)


def _tidy_deep(value):
    if isinstance(value, str):
        return _tidy(value)

    if isinstance(value, list):
        return [_tidy_deep(item) for item in value]

    if isinstance(value, dict):
        return {key: _tidy_deep(item) for key, item in value.items()}

    return value


def _clean_gap(text):
    """Keep only the gap sentence when the model wrote
    'Limitation: ...; Missing area: ...; Gap: ...'."""

    text = (text or "").strip()

    if re.search(r"\b(Limitation|Missing area)s?\s*:", text, re.I):
        match = re.search(r"\bGap\s*:\s*(.+)$", text, re.I | re.S)

        if match:
            text = match.group(1).strip()

    return text


def _build_landscape(core_topics, related_topics, concepts, research_results):
    """Evidence-based landscape: project topics vs retrieved results (no LLM)."""
    def _terms(items):
        out = []
        for item in items:
            if isinstance(item, str) and item.strip():
                out.append(item.strip())
        return out

    seen_terms = set()
    landscape_terms = []
    for term in (
        _terms(core_topics)
        + _terms(related_topics)
        + _terms(concepts)
    ):
        key = term.lower()
        if key not in seen_terms:
            seen_terms.add(key)
            landscape_terms.append(term)
    landscape_terms = landscape_terms[:6]

    result_texts = [
        f"{r.title or ''} {r.description or ''}".lower()
        for r in research_results
    ]

    landscape = []
    for term in landscape_terms:
        words = [
            w for w in re.findall(r"[a-z0-9]+", term.lower())
            if len(w) > 3
        ] or re.findall(r"[a-z0-9]+", term.lower())
        if not words:
            continue
        needed = max(1, -(-len(words) * 6 // 10))
        count = sum(
            1 for text in result_texts
            if sum(1 for w in words if w in text) >= needed
        )
        if count == 0:
            coverage = "Not found in evidence"
        elif count == 1:
            coverage = "Limited"
        elif count <= 3:
            coverage = "Moderate"
        else:
            coverage = "Strong"
        landscape.append({
            "area": term,
            "count": count,
            "total": len(research_results),
            "coverage": coverage,
        })
    return landscape


@app.get("/projects/{project_id}/research-gap")
def get_saved_research_gap(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    """Return the latest SAVED research intelligence (no regeneration)."""

    project = (
        db.query(models.Project)
        .filter(
            models.Project.id == project_id,
            models.Project.user_id == user_id
        )
        .first()
    )

    if not project:
        raise HTTPException(status_code=404, detail="Project not found.")

    saved_gap = (
        db.query(models.ResearchGap)
        .filter(models.ResearchGap.project_id == project.id)
        .order_by(models.ResearchGap.id.desc())
        .first()
    )

    saved_roadmap = (
        db.query(models.ResearchRoadmap)
        .filter(models.ResearchRoadmap.project_id == project.id)
        .order_by(models.ResearchRoadmap.id.desc())
        .first()
    )

    if not saved_gap or not saved_roadmap:
        raise HTTPException(
            status_code=404,
            detail="No saved research intelligence."
        )

    latest_run = (
        db.query(models.ResearchRun)
        .filter(models.ResearchRun.project_id == project.id)
        .order_by(models.ResearchRun.run_number.desc())
        .first()
    )

    analysis = (
        db.query(models.ProjectAnalysis)
        .filter(models.ProjectAnalysis.project_id == project.id)
        .first()
    )

    def _load(value):
        try:
            return json.loads(value) if value else []
        except (json.JSONDecodeError, TypeError):
            return []

    landscape = []
    if latest_run and analysis:
        results = (
            db.query(models.ResearchResult)
            .filter(
                models.ResearchResult.project_id == project.id,
                models.ResearchResult.research_run_id == latest_run.id
            )
            .order_by(models.ResearchResult.relevance_score.desc())
            .limit(20)
            .all()
        )
        landscape = _build_landscape(
            _load(getattr(analysis, "core_topics", None)),
            _load(getattr(analysis, "related_topics", None)),
            _load(getattr(analysis, "concepts", None)),
            results
        )

    return {
        "success": True,
        "research_gap_id": saved_gap.id,
        "research_roadmap_id": saved_roadmap.id,
        "project_id": project.id,
        "saved_at": saved_gap.created_at,
        "landscape": landscape,
        "gap": {
            "gap_summary": saved_gap.gap_summary,
            "existing_research": saved_gap.existing_research,
            "common_approaches": saved_gap.common_approaches,
            "limitations": saved_gap.limitations,
            "missing_areas": saved_gap.missing_areas,
            "research_gap": _clean_gap(saved_gap.research_gap),
            "opportunities": saved_gap.opportunities,
            "problem": saved_roadmap.problem,
            "existing_work": saved_roadmap.existing_work,
            "proposed_approach": saved_roadmap.proposed_approach,
            "technology": saved_roadmap.technology,
            "evaluation": saved_roadmap.evaluation
        }
    }


@app.post("/projects/{project_id}/research-gap")
def generate_research_gap(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    project = (
        db.query(models.Project)
        .filter(
            models.Project.id == project_id,
            models.Project.user_id == user_id
        )
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    # -----------------------------------------------------
    # GET LATEST RESEARCH RUN
    # -----------------------------------------------------

    latest_run = (
        db.query(models.ResearchRun)
        .filter(
            models.ResearchRun.project_id == project.id
        )
        .order_by(
            models.ResearchRun.run_number.desc()
        )
        .first()
    )

    if not latest_run:
        raise HTTPException(
            status_code=400,
            detail="No research run found for this project."
        )

    # -----------------------------------------------------
    # GET CURRENT RUN'S TOP RESEARCH
    # -----------------------------------------------------

    research_results = (
        db.query(models.ResearchResult)
        .filter(
            models.ResearchResult.project_id == project.id,
            models.ResearchResult.research_run_id == latest_run.id
        )
        .order_by(
            models.ResearchResult.relevance_score.desc()
        )
        .limit(20)
        .all()
    )

    if not research_results:
        raise HTTPException(
            status_code=400,
            detail="No research results found for the latest research run."
        )

    # -----------------------------------------------------
    # GET PROJECT ANALYSIS
    # -----------------------------------------------------

    analysis = (
        db.query(models.ProjectAnalysis)
        .filter(
            models.ProjectAnalysis.project_id == project.id
        )
        .first()
    )

    if not analysis:
        raise HTTPException(
            status_code=400,
            detail="Project analysis not found."
        )

    # -----------------------------------------------------
    # HELPER TO PARSE JSON FIELDS
    # -----------------------------------------------------

    def parse_json(value):
        if not value:
            return []

        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return []

    objectives = parse_json(
        getattr(analysis, "objectives", None)
    )

    technologies = parse_json(
        getattr(analysis, "technologies", None)
    )

    concepts = parse_json(
        getattr(analysis, "concepts", None)
    )

    core_topics = parse_json(
        getattr(analysis, "core_topics", None)
    )

    related_topics = parse_json(
        getattr(analysis, "related_topics", None)
    )

    research_phrases = parse_json(
        getattr(analysis, "research_phrases", None)
    )

    # -----------------------------------------------------
    # EVIDENCE-BASED RESEARCH LANDSCAPE (no LLM, instant)
    # Built from the project's own topics vs ALL retrieved results.
    # -----------------------------------------------------

    landscape = _build_landscape(
        core_topics,
        related_topics,
        concepts,
        research_results
    )

    # -----------------------------------------------------
    # BUILD COMPACT RESEARCH CONTEXT (top 8 only)
    # -----------------------------------------------------

    research_context = "\n".join(
        f"[{index}] ({result.source or 'Unknown'}) "
        f"{(result.title or 'Unknown')[:150]}: "
        f"{(result.description or 'No description.')[:250]}"
        for index, result in enumerate(
            research_results[:8],
            start=1
        )
    )

    # -----------------------------------------------------
    # CONDENSED RESEARCH INTELLIGENCE PROMPT
    # -----------------------------------------------------

    prompt = f"""You are InnovaAI's Research Intelligence Engine.
Use ONLY the project information and research evidence below.

PROJECT
Title: {project.title}
Description: {(project.description or "Not provided")[:500]}
Problem: {getattr(analysis, "problem_statement", "") or "Not available"}
Domain: {getattr(analysis, "domain", "") or "Not available"}
Objectives: {json.dumps(objectives)}
Core topics: {json.dumps(core_topics)}
Technologies: {json.dumps(technologies)}
Concepts: {json.dumps(concepts)}

RESEARCH EVIDENCE (numbered)
{research_context}

RULES
- Judge relevance by problem, task, domain and method, not keyword overlap.
  Prediction != detection, monitoring != optimization, classification != forecasting.
- Label each evidence item mentally: DIRECT (supports the project problem),
  ADJACENT (related foundation) or IRRELEVANT. Ignore IRRELEVANT items.
  Never build a gap from adjacent or irrelevant items alone, or from a region/context the project does not mention.
- Never invent papers, datasets, sensors, algorithms, tools, results, numbers,
  organizations, deployments or novelty claims. Never say "no research exists".
  Present inference as inference ("likely", "may"), never as established research.
- A limitation must be reported or clearly implied by an evidence item (cite its
  number like [2]). An absent capability is a missing area, not a proven limitation.
- Do not write any percentage or number that is not in the evidence or the project text.
- If the evidence cannot support a field, write exactly:
  "Insufficient evidence in the supplied research."

FIELDS (each 1-2 short sentences; each must add NEW information, never restate another field)
gap_summary: 1-2 sentences on what the evidence collectively shows. Do NOT restate the project problem.
existing_research: what the DIRECT/ADJACENT evidence actually demonstrates.
common_approaches: methods that recur in 2+ items, and what they are used for.
limitations: weaknesses of those approaches (what they do poorly or leave unevaluated).
missing_areas: project capabilities/contexts/evaluations the evidence barely covers.
research_gap: ONE sentence naming the single unresolved issue the project addresses. Do not repeat the limitations or missing areas text, and do not use labels such as "Limitation:" or "Gap:".
opportunities: 2-4 separate, concrete, feasible MCA-level things to build or evaluate.
problem: the student's actual problem.
existing_work: what the student can REUSE: name specific methods, datasets or tools found in the evidence. Do not repeat existing_research.
proposed_approach: input -> processing -> analysis -> output, naming only technologies allowed under "technology".
technology: copy ONLY items from the project Technologies list or named in the evidence. Do not add hardware, protocols, cloud services, databases or frameworks that are not listed; if undecided, say so.
evaluation: relevant metrics and a baseline comparison; no invented targets.

Return ONLY valid JSON with exactly these 12 keys:
{{"gap_summary":"","existing_research":"","common_approaches":"","limitations":"","missing_areas":"","research_gap":"","opportunities":["",""],"problem":"","existing_work":"","proposed_approach":"","technology":"","evaluation":""}}
"""
    print("RESEARCH INTELLIGENCE PROMPT LENGTH:", len(prompt))

    # -----------------------------------------------------
    # OLLAMA
    # -----------------------------------------------------

    try:

        from services.ollama_client import ollama_generate
        import time as _time

        _t0 = _time.time()
        response = ollama_generate(
            prompt,
            temperature=0.0,
            num_ctx=2048
        )
        print(
            "RESEARCH INTELLIGENCE GENERATION SECONDS:",
            round(_time.time() - _t0, 2)
        )

        if not response:
            raise Exception(
                "Ollama returned an empty response."
            )

        # -------------------------------------------------
        # PARSE JSON
        # -------------------------------------------------

        try:

            intelligence_data = json.loads(
                response
            )
            if (
    "existing_research" not in intelligence_data
    and "existing_work" in intelligence_data
):
                intelligence_data["existing_research"] = (
        intelligence_data["existing_work"]
    )

            print("\n========== OLLAMA RAW JSON ==========")
            print(json.dumps(intelligence_data, indent=2))
            print("=====================================\n")

        except json.JSONDecodeError:

            start = response.find("{")
            end = response.rfind("}")

            if (
                start == -1
                or end == -1
                or end <= start
            ):
                raise Exception(
                    "Ollama returned invalid JSON."
                )

            intelligence_data = json.loads(
                response[
                    start:
                    end + 1
                ]
            )

        # -------------------------------------------------
        # VALIDATE REQUIRED FIELDS
        # -------------------------------------------------

        required_fields = [
            "gap_summary",
            "existing_research",
            "common_approaches",
            "limitations",
            "missing_areas",
            "research_gap",
            "opportunities",
            "problem",
            "existing_work",
            "proposed_approach",
            "technology",
            "evaluation"
        ]

        for field in required_fields:

            if field not in intelligence_data:
                raise Exception(
                    f"Missing field: {field}"
                )

            if not str(
                intelligence_data[field]
            ).strip():

                raise Exception(
                    f"Empty field: {field}"
                )
                # -------------------------------------------------
        # NORMALIZE OPPORTUNITIES
        # -------------------------------------------------

        opportunities = intelligence_data.get(
            "opportunities",
            []
        )

        if isinstance(opportunities, str):

            try:
                parsed_opportunities = json.loads(
                    opportunities
                )

                if isinstance(
                    parsed_opportunities,
                    list
                ):
                    opportunities = parsed_opportunities
                else:
                    opportunities = [
                        opportunities
                    ]

            except (
                json.JSONDecodeError,
                TypeError
            ):

                opportunities = [
                    opportunities
                ]

        elif not isinstance(
            opportunities,
            list
        ):

            opportunities = [
                str(opportunities)
            ]

        opportunities = [
            str(item).strip()
            for item in opportunities
            if str(item).strip()
        ]

        if not opportunities:
            raise Exception(
                "No valid research opportunities returned."
            )

        intelligence_data["opportunities"] = opportunities
        # -------------------------------------------------
        # SAVE RESEARCH GAP
        # -------------------------------------------------

        research_gap = models.ResearchGap(
            project_id=project.id,
            gap_summary=intelligence_data["gap_summary"],
            existing_research=intelligence_data[
                "existing_research"
            ],
            common_approaches=intelligence_data[
                "common_approaches"
            ],
            limitations=intelligence_data[
                "limitations"
            ],
            missing_areas=intelligence_data[
                "missing_areas"
            ],
            research_gap=_clean_gap(intelligence_data["research_gap"]),
            opportunities=json.dumps(
    intelligence_data["opportunities"]
),
            created_at=datetime.utcnow().isoformat()
        )

        db.add(
            research_gap
        )

        db.flush()

        # -------------------------------------------------
        # SAVE RESEARCH ROADMAP
        # -------------------------------------------------

        research_roadmap = models.ResearchRoadmap(
            project_id=project.id,
            research_run_id=latest_run.id,

            problem=intelligence_data[
                "problem"
            ],

            existing_work=intelligence_data[
                "existing_work"
            ],

            research_gap=_clean_gap(intelligence_data["research_gap"]),

            proposed_approach=intelligence_data[
                "proposed_approach"
            ],

            technology=intelligence_data[
                "technology"
            ],

            evaluation=intelligence_data[
                "evaluation"
            ],

            created_at=datetime.utcnow().isoformat()
        )

        db.add(
            research_roadmap
        )

        db.commit()

        db.refresh(
            research_gap
        )

        db.refresh(
            research_roadmap
        )

        # -------------------------------------------------
        # RESPONSE
        # -------------------------------------------------

        return {
            "success": True,

            "research_gap_id": research_gap.id,

            "research_roadmap_id": research_roadmap.id,

            "project_id": project.id,

            "research_run_id": latest_run.id,

            "run_number": latest_run.run_number,

            "gap": {

                "gap_summary":
                    research_gap.gap_summary,

                "existing_research":
                    research_gap.existing_research,

                "common_approaches":
                    research_gap.common_approaches,

                "limitations":
                    research_gap.limitations,

                "missing_areas":
                    research_gap.missing_areas,

                "research_gap":
                    _clean_gap(research_gap.research_gap),

                "opportunities":
                    research_gap.opportunities,

                "problem":
                    research_roadmap.problem,

                "existing_work":
                    research_roadmap.existing_work,

                "proposed_approach":
                    research_roadmap.proposed_approach,

                "technology":
                    research_roadmap.technology,

                "evaluation":
                    research_roadmap.evaluation
            }
        }

    except Exception as e:

        db.rollback()

        print(
            "RESEARCH INTELLIGENCE ERROR:",
            str(e)
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "Research intelligence generation failed: "
                f"{str(e)}"
            )
        )
            
@app.get("/arxiv-search")
def arxiv_search(
    q: str,
    user_id: int = Depends(get_current_user)
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    results = search_arxiv(
        q.strip()
    )

    return {
        "success": True,
        "query": q,
        "results": results
    }


@app.get("/github-search")
def github_search(
    q: str,
    user_id: int = Depends(get_current_user)
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    results = search_github(
        q.strip()
    )

    return {
        "success": True,
        "query": q,
        "results": results
    }


@app.get("/semantic-scholar-search")
def semantic_scholar_search(
    q: str,
    user_id: int = Depends(get_current_user)
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    results = search_semantic_scholar(
        q.strip()
    )

    return {
        "success": True,
        "query": q,
        "results": results
    }


@app.get("/crossref-search")
def crossref_search(
    q: str,
    user_id: int = Depends(get_current_user)
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    results = search_crossref(
        q.strip()
    )

    return {
        "success": True,
        "query": q,
        "results": results
    }


@app.get("/doaj-search")
def doaj_search(
    q: str,
    user_id: int = Depends(get_current_user)
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    results = search_doaj(
        q.strip()
    )

    return {
        "success": True,
        "query": q,
        "results": results
    }


@app.get("/openalex-search")
def openalex_search(
    q: str,
    user_id: int = Depends(get_current_user)
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    results = search_openalex(
        q.strip()
    )

    return {
        "success": True,
        "query": q,
        "results": results
    }


@app.get("/pubmed-search")
def pubmed_search(
    q: str,
    user_id: int = Depends(get_current_user)
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    results = search_pubmed(
        q.strip()
    )

    return {
        "success": True,
        "query": q,
        "results": results
    }


@app.get("/kaggle-search")
def kaggle_search(
    q: str,
    user_id: int = Depends(get_current_user)
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    results = search_kaggle(
        q.strip()
    )

    return {
        "success": True,
        "query": q,
        "results": results
    }


@app.get("/huggingface-search")
def huggingface_search(
    q: str,
    user_id: int = Depends(get_current_user)
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    results = search_huggingface(
        q.strip(),
        max_results=10
    )

    return {
        "success": True,
        "query": q,
        "results": results
    }


@app.get("/zenodo-search")
def zenodo_search(
    q: str,
    user_id: int = Depends(get_current_user)
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    results = search_zenodo(
        q.strip(),
        max_results=10
    )

    return {
        "success": True,
        "query": q,
        "results": results
    }


@app.get("/openaire-search")
def openaire_search(
    q: str,
    user_id: int = Depends(get_current_user)
):

    if not q.strip():

        raise HTTPException(
            status_code=400,
            detail="Search query cannot be empty."
        )

    results = search_openaire(
        q.strip(),
        max_results=10
    )

    return {
        "success": True,
        "query": q,
        "results": results
    }


@app.get("/projects/{project_id}/research/arxiv")
def project_arxiv_search(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    research_phrases = json.loads(
        analysis.research_phrases
    ) if analysis.research_phrases else []

    if not research_phrases:

        raise HTTPException(
            status_code=404,
            detail="No research phrases available."
        )

    results = search_arxiv(
        research_phrases,
        max_results=10
    )

    return {
        "success": True,
        "project_id": project.id,
        "source": "arxiv",
        "research_phrases": research_phrases,
        "results": results
    }


@app.get("/projects/{project_id}/research/github")
def project_github_search(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    research_phrases = json.loads(
        analysis.research_phrases
    ) if analysis.research_phrases else []

    if not research_phrases:

        raise HTTPException(
            status_code=404,
            detail="No research phrases available."
        )

    results = search_github(
        research_phrases
    )

    return {
        "success": True,
        "project_id": project.id,
        "source": "github",
        "research_phrases": research_phrases,
        "results": results
    }


@app.get("/projects/{project_id}/research/semantic-scholar")
def project_semantic_scholar_search(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    research_phrases = json.loads(
        analysis.research_phrases
    ) if analysis.research_phrases else []

    if not research_phrases:

        raise HTTPException(
            status_code=404,
            detail="No research phrases available."
        )

    results = search_semantic_scholar(
        " ".join(research_phrases),
        max_results=10
    )

    return {
        "success": True,
        "project_id": project.id,
        "source": "semantic_scholar",
        "research_phrases": research_phrases,
        "results": results
    }


@app.get("/projects/{project_id}/research/crossref")
def project_crossref_search(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    research_phrases = json.loads(
        analysis.research_phrases
    ) if analysis.research_phrases else []

    if not research_phrases:

        raise HTTPException(
            status_code=404,
            detail="No research phrases available."
        )

    results = search_crossref(
        " ".join(research_phrases),
        max_results=10
    )

    return {
        "success": True,
        "project_id": project.id,
        "source": "crossref",
        "research_phrases": research_phrases,
        "results": results
    }


@app.get("/projects/{project_id}/research/doaj")
def project_doaj_search(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    research_phrases = json.loads(
        analysis.research_phrases
    ) if analysis.research_phrases else []

    if not research_phrases:

        raise HTTPException(
            status_code=404,
            detail="No research phrases available."
        )

    results = []

    for phrase in research_phrases:

        results.extend(
            search_doaj(
                phrase,
                max_results=10
            )
        )

    return {
        "success": True,
        "project_id": project.id,
        "source": "doaj",
        "research_phrases": research_phrases,
        "results": results
    }


@app.get("/projects/{project_id}/research/openalex")
def project_openalex_search(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    research_phrases = json.loads(
        analysis.research_phrases
    ) if analysis.research_phrases else []

    if not research_phrases:

        raise HTTPException(
            status_code=404,
            detail="No research phrases available."
        )

    results = []

    for phrase in research_phrases:

        results.extend(
            search_openalex(
                phrase,
                max_results=10
            )
        )

    return {
        "success": True,
        "project_id": project.id,
        "source": "openalex",
        "research_phrases": research_phrases,
        "results": results
    }


@app.get("/projects/{project_id}/research/pubmed")
def project_pubmed_search(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    research_phrases = json.loads(
        analysis.research_phrases
    ) if analysis.research_phrases else []

    if not research_phrases:

        raise HTTPException(
            status_code=404,
            detail="No research phrases available."
        )

    results = []

    for phrase in research_phrases:

        results.extend(
            search_pubmed(
                phrase,
                max_results=10
            )
        )

    return {
        "success": True,
        "project_id": project.id,
        "source": "pubmed",
        "research_phrases": research_phrases,
        "results": results
    }


@app.get("/projects/{project_id}/research/kaggle")
def project_kaggle_search(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    research_phrases = json.loads(
        analysis.research_phrases
    ) if analysis.research_phrases else []

    if not research_phrases:

        raise HTTPException(
            status_code=404,
            detail="No research phrases available."
        )

    results = search_kaggle(
        research_phrases,
        max_results=10
    )

    return {
        "success": True,
        "project_id": project.id,
        "source": "kaggle",
        "research_phrases": research_phrases,
        "results": results
    }


@app.get("/projects/{project_id}/research/huggingface")
def project_huggingface_search(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    research_phrases = json.loads(
        analysis.research_phrases
    ) if analysis.research_phrases else []

    if not research_phrases:

        raise HTTPException(
            status_code=404,
            detail="No research phrases available."
        )

    results = search_huggingface(
        research_phrases,
        max_results=10
    )

    return {
        "success": True,
        "project_id": project.id,
        "source": "huggingface",
        "research_phrases": research_phrases,
        "results": results
    }


@app.get("/projects/{project_id}/research/zenodo")
def project_zenodo_search(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    research_phrases = json.loads(
        analysis.research_phrases
    ) if analysis.research_phrases else []

    if not research_phrases:

        raise HTTPException(
            status_code=404,
            detail="No research phrases available."
        )

    results = search_zenodo(
        research_phrases,
        max_results=10
    )

    return {
        "success": True,
        "project_id": project.id,
        "source": "zenodo",
        "research_phrases": research_phrases,
        "results": results
    }


@app.get("/projects/{project_id}/research/openaire")
def project_openaire_search(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):

    project = db.query(
        models.Project
    ).filter(
        models.Project.id == project_id,
        models.Project.user_id == user_id
    ).first()

    if not project:

        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    analysis = db.query(
        models.ProjectAnalysis
    ).filter(
        models.ProjectAnalysis.project_id == project.id
    ).first()

    if not analysis:

        raise HTTPException(
            status_code=404,
            detail="Project analysis not found."
        )

    research_phrases = json.loads(
        analysis.research_phrases
    ) if analysis.research_phrases else []

    if not research_phrases:

        raise HTTPException(
            status_code=404,
            detail="No research phrases available."
        )

    results = search_openaire(
        research_phrases,
        max_results=10
    )

    return {
        "success": True,
        "project_id": project.id,
        "source": "openaire",
        "research_phrases": research_phrases,
        "results": results
    }


# =========================================================
# SAVED RESEARCH TOOLS: SUMMARIZE + COMPARE (no schema change)
# =========================================================

def _parse_llm_json(response, required):
    """Parse model output into a dict and check required keys."""

    if not response:
        raise Exception("Ollama returned an empty response.")

    try:
        data = json.loads(response)
    except json.JSONDecodeError:
        start = response.find("{")
        end = response.rfind("}")

        if start == -1 or end <= start:
            raise Exception("Ollama returned invalid JSON.")

        data = json.loads(response[start:end + 1])

    for key in required:
        if key not in data or not str(data[key]).strip():
            raise Exception(f"Missing field: {key}")

    return data


def _paper_text(result, limit=650):
    """Abstract text for prompts; marks papers that have no abstract."""

    text = (result.description or "").strip()

    if len(text) < 80:
        return "No abstract saved (title only)."

    return text[:limit]


def _get_saved_item(db, user_id, saved_id):
    row = (
        db.query(
            models.SavedResearch,
            models.ResearchResult,
            models.Project
        )
        .join(
            models.ResearchResult,
            models.SavedResearch.research_result_id
            == models.ResearchResult.id
        )
        .join(
            models.Project,
            models.ResearchResult.project_id == models.Project.id
        )
        .filter(
            models.SavedResearch.id == saved_id,
            models.Project.user_id == user_id
        )
        .first()
    )

    if not row:
        raise HTTPException(
            status_code=404,
            detail="Saved research not found."
        )

    return row


@app.post("/saved-research/{saved_id}/summary")
def summarize_saved_research(
    saved_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    saved_item, result, project = _get_saved_item(
        db, user_id, saved_id
    )

    description = (result.description or "").strip()

    if len(description) < 40:
        raise HTTPException(
            status_code=400,
            detail=(
                "Not enough description text saved for this resource "
                "to summarize."
            )
        )

    prompt = f"""You summarize one research resource for a student.
Use ONLY the text below. Never add methods, results, datasets or numbers
that are not in it. If the text does not say something, do not guess.

PROJECT: {project.title}
RESOURCE TITLE: {(result.title or "Untitled")[:200]}
SOURCE: {result.source or "Unknown"}
TEXT: {description[:1500]}

Return ONLY valid JSON with exactly these keys:
{{"summary":"2-3 plain sentences: what it studies and how",
"key_points":["2-4 short points taken from the text"],
"relevance":"1 sentence: how it relates to the project, or say it is only loosely related"}}
"""

    try:
        from services.ollama_client import ollama_generate_custom

        response = ollama_generate_custom(
            prompt,
            num_predict=350,
            num_ctx=2048,
            request_name="OLLAMA SUMMARY"
        )

        data = _parse_llm_json(
            response,
            ["summary", "key_points", "relevance"]
        )

        points = data["key_points"]

        if isinstance(points, str):
            points = [points]

        points = [
            str(point).strip()
            for point in points
            if str(point).strip()
        ]

        return {
            "success": True,
            "saved_id": saved_item.id,
            "summary": {
                "summary": str(data["summary"]).strip(),
                "key_points": points,
                "relevance": str(data["relevance"]).strip()
            }
        }

    except HTTPException:
        raise

    except Exception as e:
        print("SUMMARY ERROR:", str(e))

        raise HTTPException(
            status_code=500,
            detail=f"Summary generation failed: {str(e)}"
        )


class CompareRequest(BaseModel):

    saved_ids: list[int] = Field(
        min_length=2,
        max_length=3
    )


@app.post("/saved-research/compare")
def compare_saved_research(
    data: CompareRequest,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    unique_ids = list(dict.fromkeys(data.saved_ids))

    if len(unique_ids) < 2:
        raise HTTPException(
            status_code=400,
            detail="Select at least 2 different resources."
        )

    items = [
        _get_saved_item(db, user_id, saved_id)
        for saved_id in unique_ids
    ]

    project_title = items[0][2].title

    papers = "\n".join(
        f"[{index}] ({result.source or 'Unknown'}) "
        f"{(result.title or 'Untitled')[:150]}: "
        f"{(result.description or 'No description.')[:450]}"
        for index, (_, result, _) in enumerate(items, start=1)
    )

    prompt = f"""You are an academic research comparison assistant.
Compare the selected research resources for the student's project.

Use ONLY the information provided below.
Never invent or assume methods, datasets, results, metrics or limitations.

PROJECT: {project_title}

RESOURCES
{papers}

COMPARISON RULES:
- Compare each resource individually before identifying similarities.
- Mention a method as common only if it is explicitly supported by BOTH resources.
- Clearly distinguish methods, datasets, objectives and results belonging to each resource.
- Never transfer details from one paper to another.
- If information is missing, state "Not specified in the supplied resource."
- Base the best-fit decision on the project's actual objectives and requirements.
- Cite claims using resource numbers such as [1] and [2].
- Keep every section concise and avoid repeating the same information.

Return ONLY valid JSON with exactly these keys:
{{
"similarities":"1-2 sentences",
"differences":"1-2 sentences",
"strengths_limits":"1-2 sentences",
"best_fit":"1-2 sentences"
}}
"""

    try:
        from services.ollama_client import ollama_generate_custom

        response = ollama_generate_custom(
            prompt,
            num_predict=450,
            num_ctx=2560,
            request_name="OLLAMA COMPARE"
        )

        parsed = _parse_llm_json(
            response,
            [
                "similarities",
                "differences",
                "strengths_limits",
                "best_fit"
            ]
        )

        return {
            "success": True,
            "saved_ids": unique_ids,
            "titles": [
                result.title for (_, result, _) in items
            ],
            "comparison": {
                key: re.sub(
                    r"\[:\s*(\d+)\s*\]",
                    r"[\1]",
                    str(parsed[key]).strip()
                )
                for key in [
                    "similarities",
                    "differences",
                    "strengths_limits",
                    "best_fit"
                ]
            }
        }

    except HTTPException:
        raise

    except Exception as e:
        print("COMPARE ERROR:", str(e))

        raise HTTPException(
            status_code=500,
            detail=f"Comparison failed: {str(e)}"
        )


# =========================================================
# LITERATURE REVIEW (saved papers + research gap, no schema change)
# =========================================================

@app.post("/projects/{project_id}/literature-review")
def generate_literature_review(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    project = (
        db.query(models.Project)
        .filter(
            models.Project.id == project_id,
            models.Project.user_id == user_id
        )
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    rows = (
        db.query(models.SavedResearch, models.ResearchResult)
        .join(
            models.ResearchResult,
            models.SavedResearch.research_result_id
            == models.ResearchResult.id
        )
        .filter(models.SavedResearch.project_id == project.id)
        .order_by(models.SavedResearch.id.asc())
        .limit(5)
        .all()
    )

    if len(rows) < 2:
        raise HTTPException(
            status_code=400,
            detail=(
                "Save at least 2 papers for this project first "
                "(Research page -> Save)."
            )
        )

    analysis = (
        db.query(models.ProjectAnalysis)
        .filter(models.ProjectAnalysis.project_id == project.id)
        .first()
    )

    saved_gap = (
        db.query(models.ResearchGap)
        .filter(models.ResearchGap.project_id == project.id)
        .order_by(models.ResearchGap.id.desc())
        .first()
    )

    papers = "\n".join(
        f"[{index}] ({result.source or 'Unknown'}) "
        f"{(result.title or 'Untitled')[:150]}: "
        f"{_paper_text(result)}"
        for index, (_, result) in enumerate(rows, start=1)
    )

    gap_text = (
        f"{_clean_gap(saved_gap.research_gap)}"
        if saved_gap
        else "Not generated yet."
    )

    prompt = f"""You write a short literature review for a student project.
Use ONLY the project text and resources below. Cite resources as [1], [2]
using only the numbers shown. Never invent methods, datasets, results,
numbers or authors. If a resource is only loosely related to the project,
say so instead of forcing a link. If the text does not say something,
do not claim it.

PROJECT: {project.title}
PROJECT PLAN: {(project.description or "Not provided")[:350]}
PROBLEM: {(getattr(analysis, "problem_statement", "") or "Not available")[:300]}
DOMAIN: {getattr(analysis, "domain", "") or "Not available"}

RESOURCES
{papers}

RESEARCH GAP FROM EARLIER ANALYSIS
{gap_text[:500]}

Return ONLY valid JSON with exactly these keys, each 2-3 sentences of
formal academic prose:
{{"introduction":"the topic and why it matters for the project",
"approaches":"methods used in the resources, with citations",
"findings_limitations":"what the resources report and leave unaddressed, with citations",
"research_gap":"the gap, using only the research gap text above; if none, say it is not yet established",
"conclusion":"how this review motivates the project"}}
"""

    print("LITERATURE REVIEW PROMPT LENGTH:", len(prompt))

    try:
        from services.ollama_client import ollama_generate_custom

        response = ollama_generate_custom(
            prompt,
            num_predict=650,
            num_ctx=2560,
            request_name="OLLAMA LITREVIEW"
        )

        keys = [
            "introduction",
            "approaches",
            "findings_limitations",
            "research_gap",
            "conclusion"
        ]

        parsed = _parse_llm_json(response, keys)

        return {
            "success": True,
            "project_id": project.id,
            "review": {
                key: re.sub(
                    r"\b([A-Za-z]+):\1\b",
                    r"\1",
                    re.sub(
                        r"\[:\s*(\d+)\s*\]",
                        r"[\1]",
                        str(parsed[key]).strip()
                    )
                )
                for key in keys
            },
            "papers": [
                {
                    "id": saved_item.id,
                    "title": result.title,
                    "authors": result.authors,
                    "published_date": result.published_date,
                    "source": result.source,
                    "doi": result.doi,
                    "url": result.url
                }
                for saved_item, result in rows
            ]
        }

    except Exception as e:
        print("LITERATURE REVIEW ERROR:", str(e))

        raise HTTPException(
            status_code=500,
            detail=f"Literature review failed: {str(e)}"
        )


# =========================================================
# AI RESEARCH ASSISTANT (answers only from saved research)
# =========================================================

class AssistantRequest(BaseModel):

    question: str = Field(
        min_length=3,
        max_length=500
    )


@app.post("/projects/{project_id}/assistant")
def ask_research_assistant(
    project_id: int,
    data: AssistantRequest,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    project = (
        db.query(models.Project)
        .filter(
            models.Project.id == project_id,
            models.Project.user_id == user_id
        )
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    rows = (
        db.query(models.SavedResearch, models.ResearchResult)
        .join(
            models.ResearchResult,
            models.SavedResearch.research_result_id
            == models.ResearchResult.id
        )
        .filter(models.SavedResearch.project_id == project.id)
        .order_by(models.SavedResearch.id.asc())
        .limit(5)
        .all()
    )

    if not rows:
        raise HTTPException(
            status_code=400,
            detail=(
                "Save at least 1 paper for this project first "
                "(Research page -> Save)."
            )
        )

    analysis = (
        db.query(models.ProjectAnalysis)
        .filter(models.ProjectAnalysis.project_id == project.id)
        .first()
    )

    saved_gap = (
        db.query(models.ResearchGap)
        .filter(models.ResearchGap.project_id == project.id)
        .order_by(models.ResearchGap.id.desc())
        .first()
    )

    papers = "\n".join(
        f"[{index}] ({result.source or 'Unknown'}) "
        f"{(result.title or 'Untitled')[:150]}: "
        f"{_paper_text(result)}"
        for index, (_, result) in enumerate(rows, start=1)
    )

    gap_text = "Not generated yet."

    if saved_gap:
        gap_text = (
            f"Research gap: {_clean_gap(saved_gap.research_gap)} "
            f"Limitations: {saved_gap.limitations or ''}"
        )

    question = data.question.strip()

    points_template = ",".join(
        '{"source":%d,"point":""}' % number
        for number in range(1, len(rows) + 1)
    )

    prompt = f"""You are InnovaAI's research assistant for a student project.
Answer the QUESTION using ONLY the project text, saved resources and
research analysis below. Never invent papers, methods, datasets, results
or numbers.

HOW TO ANSWER
- "answer": 2 plain sentences that directly answer the question for this
  student's project.
- "points": one point per saved resource, in number order, 12-30 words
  each. Say what the resource covers (task, data, method). When the
  question is about gaps, limits or fit, also say how it differs from the
  student's project: what the project needs that this resource does not
  cover. Base every point on the resource text; that comparison is allowed.
- If a resource shows "No abstract saved", base its point on its title
  only and start the point with "Title only:".
- Never write "Not stated". Only if the whole question is unrelated to the
  saved research, answer "I can't find that in your saved research." and
  use an empty "points" list.
- Do not put [n] inside a point.
- Wording for differences: write "does not mention X", never "handles X
  poorly" or "fails at X" unless the resource text says so. Do not claim
  what traditional models struggle with unless the text says it.

PROJECT: {project.title}
PROJECT PLAN: {(project.description or "Not provided")[:350]}
PROBLEM: {(getattr(analysis, "problem_statement", "") or "Not available")[:300]}

SAVED RESOURCES
{papers}

RESEARCH ANALYSIS
{gap_text[:600]}

QUESTION: {question}

Return ONLY valid JSON, filling in EVERY point slot (there are exactly
{len(rows)} saved resources):
{{"answer":"","points":[{points_template}]}}
"""

    print("ASSISTANT PROMPT LENGTH:", len(prompt))

    try:
        from services.ollama_client import ollama_generate_custom

        response = ollama_generate_custom(
            prompt,
            num_predict=450,
            num_ctx=2560,
            request_name="OLLAMA ASSISTANT"
        )

        parsed = _parse_llm_json(response, ["answer"])

        print(
            "ASSISTANT: saved papers =", len(rows),
            "| points returned =",
            len(parsed.get("points", []) or [])
        )

        raw_points = parsed.get("points", [])

        if not isinstance(raw_points, list):
            raw_points = []

        points = []
        seen_numbers = []

        for item in raw_points:
            if not isinstance(item, dict):
                continue

            try:
                number = int(str(item.get("source")).strip("[] "))
            except (TypeError, ValueError):
                continue

            text = re.sub(
                r"\s*\[:?\s*\d+\s*\]",
                "",
                str(item.get("point", ""))
            ).strip()

            if not (1 <= number <= len(rows)) or not text:
                continue

            points.append({
                "number": number,
                "title": rows[number - 1][1].title,
                "point": text
            })

            if number not in seen_numbers:
                seen_numbers.append(number)

        covered = {point["number"] for point in points}

        for number in range(1, len(rows) + 1):
            if number not in covered:
                points.append({
                    "number": number,
                    "title": rows[number - 1][1].title,
                    "point": (
                        "The assistant gave no detail for this paper. "
                        "Ask again or open the paper."
                    )
                })

        points.sort(key=lambda point: point["number"])

        answer = re.sub(
            r"\[:\s*(\d+)\s*\]",
            r"[\1]",
            str(parsed["answer"]).strip()
        )

        return {
            "success": True,
            "answer": answer,
            "points": points,
            "sources": [
                {
                    "number": number,
                    "title": rows[number - 1][1].title
                }
                for number in seen_numbers
            ]
        }

    except Exception as e:
        print("ASSISTANT ERROR:", str(e))

        raise HTTPException(
            status_code=500,
            detail=f"Assistant failed: {str(e)}"
        )


# =========================================================
# PROJECT PROGRESS TRACKING
# Research milestones are automatic; the other phases are
# editable checklists stored in the new project_tasks table.
# =========================================================

from typing import Literal

MANUAL_PHASES = ["Development", "Testing", "Documentation"]

DEFAULT_TASKS = {
    "Development": [
        "Set up the development environment",
        "Build the core module",
        "Integrate the AI / ML model",
        "Build the user interface",
    ],
    "Testing": [
        "Write test cases",
        "Run tests and fix bugs",
        "Evaluate with the chosen metrics",
    ],
    "Documentation": [
        "Write the project report",
        "Prepare the presentation",
        "Prepare the final demo",
    ],
}


def _owned_project(db, user_id, project_id):
    project = (
        db.query(models.Project)
        .filter(
            models.Project.id == project_id,
            models.Project.user_id == user_id
        )
        .first()
    )

    if not project:
        raise HTTPException(
            status_code=404,
            detail="Project not found."
        )

    return project


def _phase_summary(name, tasks, automatic):
    done = sum(1 for task in tasks if task["done"])
    total = len(tasks)

    return {
        "name": name,
        "automatic": automatic,
        "done": done,
        "total": total,
        "percent": round(done * 100 / total) if total else 0,
        "tasks": tasks
    }


def _seed_default_tasks(db, project):
    """Add the starter checklist once, when a project has no tasks yet."""

    existing = (
        db.query(models.ProjectTask)
        .filter(models.ProjectTask.project_id == project.id)
        .count()
    )

    if existing:
        return

    for phase, titles in DEFAULT_TASKS.items():
        for title in titles:
            db.add(
                models.ProjectTask(
                    project_id=project.id,
                    phase=phase,
                    title=title,
                    done=0,
                    created_at=datetime.utcnow().isoformat()
                )
            )

    db.commit()


def _short(text, limit=110):
    """Cut at a word boundary instead of mid-word."""

    text = (text or "").strip()

    if len(text) <= limit:
        return text

    return text[:limit].rsplit(" ", 1)[0].rstrip(",;:( ") + "..."


def _stage_task_title(stage):
    """'Input: Rainfall, ...' -> 'Build input step: Rainfall, ...'"""

    match = re.match(r"^([A-Za-z][A-Za-z /-]{1,25}):\s*(.+)$", stage)

    if match:
        label, detail = match.group(1).lower(), match.group(2)
        return _short(f"Build {label} step: {detail}")

    return _short(f"Implement: {stage}")


def _stage_key(stage):
    """Text that appears in both old and new task titles for a stage."""

    match = re.match(r"^([A-Za-z][A-Za-z /-]{1,25}):\s*(.+)$", stage)
    detail = match.group(2) if match else stage

    return detail.strip().lower()[:50]


@app.get("/projects/{project_id}/progress")
def get_project_progress(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    project = _owned_project(db, user_id, project_id)

    _seed_default_tasks(db, project)

    has_analysis = (
        db.query(models.ProjectAnalysis)
        .filter(models.ProjectAnalysis.project_id == project.id)
        .first()
        is not None
    )

    has_run = (
        db.query(models.ResearchRun)
        .filter(models.ResearchRun.project_id == project.id)
        .first()
        is not None
    )

    saved_count = (
        db.query(models.SavedResearch)
        .filter(models.SavedResearch.project_id == project.id)
        .count()
    )

    has_gap = (
        db.query(models.ResearchGap)
        .filter(models.ResearchGap.project_id == project.id)
        .first()
        is not None
    )

    research_tasks = [
        {"id": None, "title": "Project analysis completed", "done": has_analysis},
        {"id": None, "title": "Research search completed", "done": has_run},
        {"id": None, "title": "At least 3 papers saved", "done": saved_count >= 3},
        {"id": None, "title": "Research Intelligence generated", "done": has_gap},
    ]

    phases = [_phase_summary("Research", research_tasks, True)]

    for phase in MANUAL_PHASES:
        rows = (
            db.query(models.ProjectTask)
            .filter(
                models.ProjectTask.project_id == project.id,
                models.ProjectTask.phase == phase
            )
            .order_by(models.ProjectTask.id.asc())
            .all()
        )

        phases.append(
            _phase_summary(
                phase,
                [
                    {
                        "id": row.id,
                        "title": row.title,
                        "done": bool(row.done)
                    }
                    for row in rows
                ],
                False
            )
        )

    total = sum(phase["total"] for phase in phases)
    done = sum(phase["done"] for phase in phases)

    return {
        "success": True,
        "project_id": project.id,
        "project_title": project.title,
        "overall_percent": round(done * 100 / total) if total else 0,
        "phases": phases
    }


class TaskCreate(BaseModel):

    phase: Literal["Development", "Testing", "Documentation"]

    title: str = Field(
        min_length=2,
        max_length=120
    )


class TaskUpdate(BaseModel):

    done: bool


@app.post("/projects/{project_id}/progress/tasks")
def add_project_task(
    project_id: int,
    data: TaskCreate,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    project = _owned_project(db, user_id, project_id)

    task = models.ProjectTask(
        project_id=project.id,
        phase=data.phase,
        title=data.title.strip(),
        done=0,
        created_at=datetime.utcnow().isoformat()
    )

    db.add(task)
    db.commit()
    db.refresh(task)

    return {"success": True, "task_id": task.id}


@app.put("/projects/{project_id}/progress/tasks/{task_id}")
def update_project_task(
    project_id: int,
    task_id: int,
    data: TaskUpdate,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    project = _owned_project(db, user_id, project_id)

    task = (
        db.query(models.ProjectTask)
        .filter(
            models.ProjectTask.id == task_id,
            models.ProjectTask.project_id == project.id
        )
        .first()
    )

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found."
        )

    task.done = 1 if data.done else 0
    db.commit()

    return {"success": True}


@app.delete("/projects/{project_id}/progress/tasks/{task_id}")
def delete_project_task(
    project_id: int,
    task_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    project = _owned_project(db, user_id, project_id)

    task = (
        db.query(models.ProjectTask)
        .filter(
            models.ProjectTask.id == task_id,
            models.ProjectTask.project_id == project.id
        )
        .first()
    )

    if not task:
        raise HTTPException(
            status_code=404,
            detail="Task not found."
        )

    db.delete(task)
    db.commit()

    return {"success": True}


# =========================================================
# PROJECT REPORT (assembled from saved data, no AI call)
# =========================================================

@app.get("/projects/{project_id}/report")
def get_project_report(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    project = _owned_project(db, user_id, project_id)

    def _json_list(value):
        try:
            data = json.loads(value) if value else []
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, TypeError):
            return []

    analysis = (
        db.query(models.ProjectAnalysis)
        .filter(models.ProjectAnalysis.project_id == project.id)
        .first()
    )

    analysis_data = None

    if analysis:
        analysis_data = {
            "domain": analysis.domain,
            "problem_statement": analysis.problem_statement,
            "objectives": _json_list(analysis.objectives),
            "technologies": _json_list(analysis.technologies),
            "core_topics": _json_list(analysis.core_topics)
        }

    saved_gap = (
        db.query(models.ResearchGap)
        .filter(models.ResearchGap.project_id == project.id)
        .order_by(models.ResearchGap.id.desc())
        .first()
    )

    saved_roadmap = (
        db.query(models.ResearchRoadmap)
        .filter(models.ResearchRoadmap.project_id == project.id)
        .order_by(models.ResearchRoadmap.id.desc())
        .first()
    )

    intelligence = None

    if saved_gap and saved_roadmap:
        intelligence = {
            "gap_summary": saved_gap.gap_summary,
            "existing_research": saved_gap.existing_research,
            "common_approaches": saved_gap.common_approaches,
            "limitations": saved_gap.limitations,
            "missing_areas": saved_gap.missing_areas,
            "research_gap": _clean_gap(saved_gap.research_gap),
            "opportunities": _json_list(saved_gap.opportunities),
            "problem": saved_roadmap.problem,
            "existing_work": saved_roadmap.existing_work,
            "proposed_approach": saved_roadmap.proposed_approach,
            "technology": saved_roadmap.technology,
            "evaluation": saved_roadmap.evaluation
        }

    rows = (
        db.query(models.SavedResearch, models.ResearchResult)
        .join(
            models.ResearchResult,
            models.SavedResearch.research_result_id
            == models.ResearchResult.id
        )
        .filter(models.SavedResearch.project_id == project.id)
        .order_by(models.SavedResearch.id.asc())
        .all()
    )

    progress = None

    try:
        progress = get_project_progress(project.id, user_id, db)
    except Exception as e:
        print("REPORT PROGRESS ERROR:", str(e))

    return {
        "success": True,
        "project": {
            "id": project.id,
            "title": project.title,
            "description": project.description
        },
        "analysis": _tidy_deep(analysis_data),
        "intelligence": _tidy_deep(intelligence),
        "papers": [
            {
                "id": saved_item.id,
                "title": result.title,
                "authors": result.authors,
                "published_date": result.published_date,
                "source": result.source,
                "doi": result.doi,
                "url": result.url
            }
            for saved_item, result in rows
        ],
        "progress": (
            {
                "overall_percent": progress["overall_percent"],
                "phases": [
                    {
                        "name": phase["name"],
                        "done": phase["done"],
                        "total": phase["total"],
                        "percent": phase["percent"]
                    }
                    for phase in progress["phases"]
                ]
            }
            if progress
            else None
        )
    }


# =========================================================
# PROJECT DEVELOPMENT PLAN (derived from the saved roadmap,
# no AI call; can push tasks into the Progress tracker)
# =========================================================

def _split_steps(text, limit=8):
    """Split 'A -> B -> C' style text into short step titles."""

    text = (text or "").strip()

    if not text:
        return []

    parts = re.split(r"\s*(?:->|\u2192|=>|;|\n)\s*", text)

    if len(parts) == 1:
        parts = re.split(r"(?<=[.!?])\s+", text)

    steps = []

    for part in parts:
        step = re.sub(
            r"^\s*(?:\d+[.)]|[-*])\s*",
            "",
            part
        ).strip(" .")

        if len(step) > 2 and step not in steps:
            steps.append(step[:100])

    return steps[:limit]


def _split_technologies(text, limit=10):
    """Split a technology list on commas that are not inside brackets."""

    items = re.split(r",\s*(?![^()]*\))|;", text or "")

    tech = []

    for item in items:
        name = re.sub(
            r"^\s*(?:and\s+)?",
            "",
            item.strip(" .")
        ).strip()

        if len(name) > 1 and name not in tech:
            tech.append(name[:80])

    return tech[:limit]


@app.get("/projects/{project_id}/development")
def get_development_plan(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    project = _owned_project(db, user_id, project_id)

    roadmap = (
        db.query(models.ResearchRoadmap)
        .filter(models.ResearchRoadmap.project_id == project.id)
        .order_by(models.ResearchRoadmap.id.desc())
        .first()
    )

    if not roadmap:
        raise HTTPException(
            status_code=404,
            detail="No roadmap yet. Run Research Intelligence first."
        )

    return {
        "success": True,
        "project_id": project.id,
        "project_title": project.title,
        "problem": roadmap.problem,
        "research_gap": _clean_gap(roadmap.research_gap),
        "stages": _split_steps(roadmap.proposed_approach),
        "technologies": _split_technologies(roadmap.technology),
        "evaluation": roadmap.evaluation
    }


@app.post("/projects/{project_id}/development/import")
def import_development_plan(
    project_id: int,
    user_id: int = Depends(get_current_user),
    db=Depends(get_db)
):
    project = _owned_project(db, user_id, project_id)

    roadmap = (
        db.query(models.ResearchRoadmap)
        .filter(models.ResearchRoadmap.project_id == project.id)
        .order_by(models.ResearchRoadmap.id.desc())
        .first()
    )

    if not roadmap:
        raise HTTPException(
            status_code=404,
            detail="No roadmap yet. Run Research Intelligence first."
        )

    _seed_default_tasks(db, project)

    # Replace unfinished tasks made by an earlier import, so renamed
    # titles show up. Finished tasks are never touched.
    replaced = 0

    for row in (
        db.query(models.ProjectTask)
        .filter(
            models.ProjectTask.project_id == project.id,
            models.ProjectTask.done == 0
        )
        .all()
    ):
        if row.phase in ("Development", "Testing") and (
            row.title.startswith("Implement: ")
            or row.title.startswith("Evaluate: ")
            or re.match(r"^Build .+ step: ", row.title)
        ):
            db.delete(row)
            replaced += 1

    db.flush()

    kept_titles = [
        row.title.strip().lower()
        for row in db.query(models.ProjectTask)
        .filter(models.ProjectTask.project_id == project.id)
        .all()
    ]

    wanted = [
        ("Development", _stage_task_title(stage), _stage_key(stage))
        for stage in _split_steps(roadmap.proposed_approach)
    ]

    wanted.append((
        "Development",
        "Connect all stages into one working system",
        "connect all stages into one working system"
    ))

    evaluation = (roadmap.evaluation or "").strip()

    if evaluation:
        wanted.append((
            "Testing",
            _short(f"Evaluate: {evaluation}"),
            evaluation.lower()[:40]
        ))

    added = 0

    for phase, title, key in wanted:
        if any(key in existing for existing in kept_titles):
            continue

        db.add(
            models.ProjectTask(
                project_id=project.id,
                phase=phase,
                title=title,
                done=0,
                created_at=datetime.utcnow().isoformat()
            )
        )

        kept_titles.append(title.strip().lower())
        added += 1

    db.commit()

    return {
        "success": True,
        "added": added,
        "replaced": replaced
    }

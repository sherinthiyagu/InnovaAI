from sqlalchemy import Column, Integer, String, Text, ForeignKey
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password = Column(String, nullable=False)
    
class Project(Base):
    __tablename__ = "projects"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(
        Integer,
        ForeignKey("users.id"),
        nullable=False
    )

    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)

    status = Column(
    String,
    nullable=False,
    default="analyzing"
)
    
    total_resources_analyzed = Column(
    Integer,
    default=0,
    nullable=False
)
    
class ResearchRun(Base):
    __tablename__ = "research_runs"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    project_id = Column(
        Integer,
        ForeignKey("projects.id"),
        nullable=False
    )

    run_number = Column(
        Integer,
        nullable=False
    )

    total_resources_analyzed = Column(
        Integer,
        nullable=False,
        default=0
    )

    total_results = Column(
        Integer,
        nullable=False,
        default=0
    )

    created_at = Column(
        String,
        nullable=False
    )
    
class ProjectAnalysis(Base):
    __tablename__ = "project_analyses"

    id = Column(Integer, primary_key=True, index=True)

    project_id = Column(
        Integer,
        ForeignKey("projects.id"),
        nullable=False
    )

    domain = Column(String, nullable=False)

    problem_statement = Column(
        Text,
        nullable=True
    )

    objectives = Column(
        Text,
        nullable=True
    )

    keywords = Column(
        Text,
        nullable=True
    )

    technologies = Column(
        Text,
        nullable=True
    )

    concepts = Column(
        Text,
        nullable=True
    )
    
    core_topics = Column(
    Text,
    nullable=True
)

    related_topics = Column(
    Text,
    nullable=True
)

    research_phrases = Column(
    Text,
    nullable=True
)
    
class ResearchResult(Base):
    __tablename__ = "research_results"

    id = Column(Integer, primary_key=True, index=True)

    project_id = Column(
        Integer,
        ForeignKey("projects.id"),
        nullable=False
    )
    
    research_run_id = Column(
    Integer,
    ForeignKey(
        "research_runs.id",
        ondelete="CASCADE"
    ),
    nullable=False
   )   

    source = Column(
        String,
        nullable=False
    )

    title = Column(
        Text,
        nullable=False
    )

    description = Column(
        Text,
        nullable=True
    )

    url = Column(
        Text,
        nullable=True
    )

    authors = Column(
        Text,
        nullable=True
    )

    published_date = Column(
        String,
        nullable=True
    )

    external_id = Column(
        String,
        nullable=True
    )

    doi = Column(
        String,
        nullable=True
    )

    research_phrase = Column(
        Text,
        nullable=True
    )

    relevance_score = Column(
        Integer,
        nullable=True
    )
    
class ResearchInsight(Base):
    __tablename__ = "research_insights"

    id = Column(
        Integer,
        primary_key=True,
        index=True
    )

    project_id = Column(
        Integer,
        ForeignKey("projects.id"),
        nullable=False
    )

    research_result_id = Column(
        Integer,
        ForeignKey(
            "research_results.id",
            ondelete="CASCADE"
        ),
        nullable=False
    )

    relevance_score = Column(
        Integer,
        nullable=True
    )

    relevance_level = Column(
        String,
        nullable=True
    )

    why_useful = Column(
        Text,
        nullable=True
    )

    matches = Column(
        Text,
        nullable=True
    )

    differences = Column(
        Text,
        nullable=True
    )

    existing_approach = Column(
        Text,
        nullable=True
    )

    limitations = Column(
        Text,
        nullable=True
    )

    innovation_opportunities = Column(
        Text,
        nullable=True
    )

    created_at = Column(
        String,
        nullable=False
    )
    
class ResearchRoadmap(Base):
    __tablename__ = "research_roadmaps"

    id = Column(Integer, primary_key=True, index=True)

    project_id = Column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False
    )

    research_run_id = Column(
        Integer,
        ForeignKey("research_runs.id", ondelete="CASCADE"),
        nullable=True
    )

    problem = Column(Text, nullable=False)
    existing_work = Column(Text, nullable=False)
    research_gap = Column(Text, nullable=False)
    proposed_approach = Column(Text, nullable=False)
    technology = Column(Text, nullable=False)
    evaluation = Column(Text, nullable=False)

    created_at = Column(String, nullable=False)
    
class ResearchGap(Base):
    __tablename__ = "research_gaps"

    id = Column(Integer, primary_key=True, index=True)

    project_id = Column(
        Integer,
        ForeignKey("projects.id", ondelete="CASCADE"),
        nullable=False
    )

    gap_summary = Column(Text, nullable=False)
    existing_research = Column(Text, nullable=False)
    common_approaches = Column(Text, nullable=False)
    limitations = Column(Text, nullable=False)
    missing_areas = Column(Text, nullable=False)
    research_gap = Column(Text, nullable=False)
    opportunities = Column(Text, nullable=False)

    created_at = Column(String, nullable=False)
    
class SavedResearch(Base):
    __tablename__ = "saved_research"

    id = Column(Integer, primary_key=True, index=True)

    project_id = Column(
        Integer,
        ForeignKey("projects.id"),
        nullable=False
    )

    research_result_id = Column(
    Integer,
    ForeignKey(
        "research_results.id",
        ondelete="CASCADE"
    ),
    nullable=False
)


class ProjectTask(Base):
    __tablename__ = "project_tasks"

    id = Column(Integer, primary_key=True, index=True)

    project_id = Column(
        Integer,
        ForeignKey("projects.id"),
        nullable=False,
        index=True
    )

    phase = Column(String, nullable=False)

    title = Column(String, nullable=False)

    done = Column(Integer, nullable=False, default=0)

    created_at = Column(String, nullable=True)

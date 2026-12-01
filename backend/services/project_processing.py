import json

from database import SessionLocal
import models

from services.project_analyzer import analyze_project


def process_project_analysis(
    project_id: int,
    title: str,
    description: str
):
    db = SessionLocal()

    try:
        project = db.query(
            models.Project
        ).filter(
            models.Project.id == project_id
        ).first()

        if not project:
            return

        project.status = "analyzing"
        db.commit()

        analysis = analyze_project(
            title,
            description
        )

        research_phrases = analysis.get(
            "research_phrases",
            []
        )

        new_analysis = models.ProjectAnalysis(
            project_id=project.id,

            domain=analysis.get(
                "domain",
                ""
            ),

            problem_statement=analysis.get(
                "problem_statement",
                ""
            ),

            objectives=json.dumps(
                analysis.get(
                    "objectives",
                    []
                )
            ),

            keywords=json.dumps(
                analysis.get(
                    "keywords",
                    []
                )
            ),

            technologies=json.dumps(
                analysis.get(
                    "technologies",
                    []
                )
            ),

            concepts=json.dumps(
                analysis.get(
                    "concepts",
                    []
                )
            ),

            core_topics=json.dumps(
                analysis.get(
                    "core_topics",
                    []
                )
            ),

            related_topics=json.dumps(
                analysis.get(
                    "related_topics",
                    []
                )
            ),

            research_phrases=json.dumps(
                research_phrases
            )
        )

        db.add(new_analysis)

        project.status = "completed"

        db.commit()

    except Exception as e:

        db.rollback()

        project = db.query(
            models.Project
        ).filter(
            models.Project.id == project_id
        ).first()

        if project:
            project.status = "failed"
            db.commit()

        print(
            f"Project analysis failed: {e}"
        )

    finally:
        db.close()
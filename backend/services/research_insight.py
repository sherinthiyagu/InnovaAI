import json
import os
from typing import Any
import time

import httpx
from dotenv import load_dotenv

load_dotenv()


OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://127.0.0.1:11434"
).rstrip("/")

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen3:4b"
)

OLLAMA_TIMEOUT = float(
    os.getenv("OLLAMA_TIMEOUT", "1800")
)


def _clean_text(value: Any) -> str:
    if value is None:
        return ""

    if isinstance(value, list):
        return ", ".join(
            str(item).strip()
            for item in value
            if str(item).strip()
        )

    return str(value).strip()


def _build_prompt(
    project: dict,
    resource: dict
) -> str:

    project_title = _clean_text(
        project.get("title")
    )

    project_description = _clean_text(
        project.get("description")
    )

    project_analysis = project.get(
        "analysis",
        {}
    )

    resource_title = _clean_text(
        resource.get("title")
    )

    resource_description = _clean_text(
        resource.get("description")
    )

    resource_source = _clean_text(
        resource.get("source")
    )

    resource_url = _clean_text(
        resource.get("url")
    )

    return f"""
You are an AI research intelligence system.

Analyze one selected research resource against the student's project.

PROJECT
Title:
{project_title}

Description:
{project_description}

Project Analysis:
{json.dumps(project_analysis, ensure_ascii=False)}

SELECTED RESOURCE
Title:
{resource_title}

Description:
{resource_description}

Source:
{resource_source}

URL:
{resource_url}

Your task is to determine how useful this resource is for the student's project.

IMPORTANT:
- Compare the actual research problem, domain, objective, application,
  approach, and technology.
- Do not give a high relevance score merely because the same technology
  or generic words appear.
- Different domains or different research problems must reduce relevance.
- Explain both similarities and differences.
- Do not invent details that are not supported by the project or resource.
- Innovation opportunities must be realistic extensions or improvements,
  not random ideas.

Return ONLY valid JSON.

Use exactly this structure:

{{
  "relevance_score": 0,
  "relevance_level": "",
  "why_useful": "",
  "matches": [],
  "differences": [],
  "existing_approach": "",
  "limitations": [],
  "innovation_opportunities": []
}}

Rules:
- relevance_score must be an integer from 0 to 100.
- relevance_level must be one of:
  "Highly Relevant",
  "Relevant",
  "Partially Relevant",
  "Low Relevance",
  "Not Relevant".
- matches must contain concise strings.
- differences must contain concise strings.
- limitations must contain concise strings.
- innovation_opportunities must contain concise strings.
- No markdown.
- No extra text outside the JSON.
"""


async def generate_research_insight(
    project: dict,
    resource: dict
) -> dict:
    
    start_time = time.time()

    prompt = _build_prompt(
        project,
        resource
    )

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "format": "json",
        "options": {
            "temperature": 0.1,
            "num_predict": 600
        }
    }

    async with httpx.AsyncClient(
        timeout=OLLAMA_TIMEOUT
    ) as client:

        response = await client.post(
            f"{OLLAMA_URL}/api/generate",
            json=payload
        )

        response.raise_for_status()

        data = response.json()

    raw_response = data.get(
        "response",
        ""
    ).strip()

    if not raw_response:
        raise ValueError(
            "Ollama returned an empty response."
        )

    try:
        result = json.loads(
            raw_response
        )
    except json.JSONDecodeError as exc:
        raise ValueError(
            "Ollama returned invalid JSON."
        ) from exc

    if not isinstance(result, dict):
        raise ValueError(
            "Research insight response must be a JSON object."
        )

    score = result.get(
        "relevance_score",
        0
    )

    try:
        score = int(score)
    except (TypeError, ValueError):
        score = 0

    score = max(
        0,
        min(100, score)
    )

    result["relevance_score"] = score

    result.setdefault(
        "relevance_level",
        "Not Relevant"
    )

    result.setdefault(
        "why_useful",
        ""
    )

    result.setdefault(
        "matches",
        []
    )

    result.setdefault(
        "differences",
        []
    )

    result.setdefault(
        "existing_approach",
        ""
    )

    result.setdefault(
        "limitations",
        []
    )

    result.setdefault(
        "innovation_opportunities",
        []
    )
    elapsed_time = time.time() - start_time

    print(
        f"Research Insight completed in {elapsed_time:.2f} seconds"
    )
    return result
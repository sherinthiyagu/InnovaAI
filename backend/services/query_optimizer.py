import json
from typing import Any

from services.ollama_client import (
    ollama_generate,
    _extract_json
)


# =========================================================
# NORMALIZE QUERY LIST
# =========================================================

def _clean_queries(
    queries: Any,
    original_query: str
) -> list[str]:

    if not isinstance(queries, list):
        queries = []

    cleaned = []
    seen = set()

    for query in queries:

        if not isinstance(query, str):
            continue

        query = " ".join(
            query.strip().split()
        )

        if not query:
            continue

        normalized = query.lower()

        if normalized in seen:
            continue

        seen.add(normalized)
        cleaned.append(query)

    # Always preserve original query
    original_query = " ".join(
        original_query.strip().split()
    )

    if (
        original_query
        and original_query.lower() not in seen
    ):

        cleaned.insert(
            0,
            original_query
        )

    return cleaned


# =========================================================
# QUERY OPTIMIZER
# =========================================================

def optimize_query(
    query: str,
    max_queries: int = 5
) -> dict[str, Any]:

    if not isinstance(query, str):

        return {
            "original_query": "",
            "search_queries": []
        }

    query = " ".join(
        query.strip().split()
    )

    if not query:

        return {
            "original_query": "",
            "search_queries": []
        }

    prompt = f"""
You are a research search query optimizer.

USER RESEARCH QUERY:

{query}

Your task is to generate search query variations that will
help retrieve relevant research resources from different
academic and research platforms.

The search platforms may include:

- Crossref
- arXiv
- Zenodo
- DOAJ
- GitHub
- Hugging Face
- other research databases

IMPORTANT:

Understand the user's actual research intent.

Identify important concepts such as:

- domain
- research problem
- task
- target entity
- method
- technology
- application

Generate between 2 and {max_queries} useful search queries.

RULES:

- Preserve the original research intent.
- Do not change the primary domain.
- Do not introduce unrelated domains.
- Do not generate overly broad queries.
- Do not generate duplicate queries.
- Prefer natural keyword-based search phrases.
- Do not use API-specific syntax.
- Do not add fields such as "all:".
- Do not use quotation marks.
- Do not create long sentences.
- Each search query should normally contain important concepts
  from the user's intent.

The original query should also be included.

OUTPUT:

Return ONLY valid JSON.

Required format:

{{
    "original_query": "{query}",
    "search_queries": [
        "query variation 1",
        "query variation 2"
    ]
}}
"""

    print(
        "\nQUERY OPTIMIZER STARTED"
    )

    print(
        "QUERY OPTIMIZER INPUT:",
        query
    )

    response = ollama_generate(
        prompt,
        temperature=0.0
    )

    # -----------------------------------------------------
    # FALLBACK
    # -----------------------------------------------------

    if not response:

        print(
            "QUERY OPTIMIZER: "
            "Ollama unavailable"
        )

        return {
            "original_query": query,
            "search_queries": [query]
        }

    # -----------------------------------------------------
    # PARSE RESPONSE
    # -----------------------------------------------------

    data = _extract_json(
        response
    )

    if not isinstance(data, dict):

        print(
            "QUERY OPTIMIZER: "
            "Invalid Ollama response"
        )

        return {
            "original_query": query,
            "search_queries": [query]
        }

    search_queries = _clean_queries(
        data.get(
            "search_queries",
            []
        ),
        query
    )

    # -----------------------------------------------------
    # LIMIT QUERIES
    # -----------------------------------------------------

    search_queries = search_queries[
        :max_queries
    ]

    if not search_queries:

        search_queries = [query]

    optimized = {

        "original_query": query,

        "search_queries":
            search_queries
    }

    print(
        "\nQUERY OPTIMIZER RESULTS:"
    )

    for index, search_query in enumerate(
        search_queries,
        1
    ):

        print(
            f"{index}.",
            search_query
        )

    return optimized


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":

    result = optimize_query(
        "crop disease detection using deep learning"
    )

    print(
        "\nFINAL OPTIMIZED QUERY:"
    )

    print(
        json.dumps(
            result,
            indent=2,
            ensure_ascii=False
        )
    )
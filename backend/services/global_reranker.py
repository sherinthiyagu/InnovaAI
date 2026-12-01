import json
import re
from typing import Any, Dict, List

from services.ollama_client import ollama_generate_reranker


GLOBAL_RERANK_MAX_CANDIDATES = 20
GLOBAL_RERANK_BATCH_SIZE = 10


def normalize_score(score: Any) -> float:
    try:
        value = float(score)
    except (TypeError, ValueError):
        return 0.0

    if 0.0 <= value <= 1.0:
        value *= 100.0

    return max(0.0, min(100.0, value))


def get_existing_score(item: Dict[str, Any]) -> float:
    for key in (
    "relevance_score",
    "score",
    "semantic_score",
    "global_semantic_score",
    "final_score",
):
        if key in item:
            return normalize_score(item[key])

    return 0.0


def build_global_candidate(
    item: Dict[str, Any],
    candidate_id: str,
) -> Dict[str, Any]:

    title = (
        item.get("title")
        or item.get("name")
        or item.get("paper_title")
        or ""
    )

    description = (
        item.get("description")
        or item.get("abstract")
        or item.get("summary")
        or ""
    )

    tags = (
        item.get("tags")
        or item.get("keywords")
        or item.get("topics")
        or []
    )

    if isinstance(tags, list):
        tags = ", ".join(
            str(tag)
            for tag in tags[:10]
        )
    else:
        tags = str(tags)

    return {
        "id": candidate_id,
        "title": str(title)[:250],
        "description": str(description)[:250],
        "tags": str(tags)[:150],
        "source": str(
            item.get("source")
            or item.get("provider")
            or ""
        )[:50],
        "resource_type": str(
            item.get("resource_type")
            or item.get("type")
            or item.get("source_type")
            or ""
        )[:50],
        "date": str(
            item.get("published_date")
            or item.get("publication_date")
            or item.get("date")
            or ""
        )[:30],
    }


def _extract_json(response: str) -> Any:
    if not response:
        return None

    text = response.strip()

    text = re.sub(
        r"^```(?:json)?\s*",
        "",
        text,
        flags=re.IGNORECASE,
    )

    text = re.sub(
        r"\s*```$",
        "",
        text,
        flags=re.IGNORECASE,
    )

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    object_match = re.search(
        r"\{.*\}",
        text,
        flags=re.DOTALL,
    )

    if object_match:
        try:
            return json.loads(
                object_match.group(0)
            )
        except json.JSONDecodeError:
            pass

    array_match = re.search(
        r"\[.*\]",
        text,
        flags=re.DOTALL,
    )

    if array_match:
        try:
            return json.loads(
                array_match.group(0)
            )
        except json.JSONDecodeError:
            pass

    return None


def _validate_batch_response(
    parsed: Any,
    candidate_ids: List[str],
) -> bool:

    if not isinstance(parsed, dict):
        return False

    results = parsed.get("results")

    if not isinstance(results, list):
        return False

    if len(results) != len(candidate_ids):
        return False

    expected_ids = set(candidate_ids)
    received_ids = set()

    for result in results:

        if not isinstance(result, dict):
            return False

        candidate_id = result.get("id")
        score = result.get("score")

        if candidate_id not in expected_ids:
            return False

        if candidate_id in received_ids:
            return False

        try:
            score_value = float(score)
        except (TypeError, ValueError):
            return False

        if not 0.0 <= score_value <= 100.0:
            return False

        received_ids.add(candidate_id)

    return received_ids == expected_ids


def _score_batch(
    query: str,
    batch: List[Dict[str, Any]],
    compact: bool = False,
) -> Dict[str, float]:
    
    if not batch:
        return {}

    candidate_ids = [
        candidate["candidate"]["id"]
        for candidate in batch
    ]

    candidate_data = [
        candidate["candidate"]
        for candidate in batch
    ]

    if compact:
        prompt = f"""
You are evaluating research-resource relevance.

USER RESEARCH QUERY:
{query}

Score every candidate independently from 0 to 100.

Compare:
- research domain
- research problem
- research task
- objective
- application/context
- method/technology
- target entity
- resource type
- practical usefulness

Priority:
Research problem and task are strongest.
Domain, target entity, and application/context are also important.
Method/technology matters only after problem/task relevance is established.

Scoring guidance:
90-100: Direct problem and task match.
70-89: Strong practical relevance with minor differences.
40-69: Partial relevance or limited usefulness.
20-39: Weak relationship.
0-19: Unrelated research problem or domain.

Do not give a high score from keyword, technology, model, or general-domain overlap alone.

Detection, classification, prediction, segmentation, recognition,
identification, forecasting, retrieval, and generation are different tasks.

Do not treat a shared dataset, model, or technology
as proof that two research problems are equivalent.

Clearly different domains should receive lower scores unless the
resource has direct practical transferable value.

Evaluate each candidate independently.
Do not use candidate ID or candidate order as a relevance signal.

Return ONLY valid JSON:
{{"results":[{{"id":"A","score":0}}]}}

Rules:
- Include every candidate exactly once.
- Score must be an integer from 0 to 100.
- No explanations.
- No markdown.
- No extra fields.

CANDIDATES:
{json.dumps(
    candidate_data,
    ensure_ascii=False,
    separators=(",", ":")
)}
""".strip()

    else:
        prompt = f"""
You are evaluating research-resource relevance.

Your ONLY task is to assign an independent relevance score
from 0 to 100 to each resource.

USER RESEARCH QUERY:
{query}

SCORING CRITERIA:

90-100:
Direct or almost exact match to the research problem,
task, domain, and intended use.

80-89:
Very strong match with only minor differences.

70-79:
Strongly related and practically useful, but one
important aspect differs.

60-69:
Relevant and potentially useful but does not directly
solve the exact research problem.

40-59:
Weak relationship with limited practical usefulness.

20-39:
Mostly unrelated with only general overlap.

0-19:
Clearly unrelated.

EVALUATE:

1. Research domain
2. Research problem
3. Research task
4. Objective
5. Application/context
6. Method or technology
7. Target entity
8. Resource type
9. Practical usefulness

IMPORTANT:

The research TASK is more important than generic keyword overlap.

Detection, classification, prediction, segmentation,
recognition, identification, forecasting, retrieval,
and generation are different tasks.

Do not treat them as identical.

Do not give a high score merely because the same words,
technology, model, or general domain appear.

Use ONLY the information supplied for each candidate.

Do not infer missing information.

Each candidate must be evaluated independently.

Do NOT use candidate ID, candidate order, position,
alphabetical order, or number as a relevance signal.

Candidate IDs are arbitrary labels.

Do not assign scores based on ID.

Do not automatically create descending scores.

Do not use a fixed scoring pattern.

Different candidates may have similar scores when their
actual relevance is similar.

OUTPUT:

Return ONLY valid JSON.

Required format:

{{
  "results": [
    {{"id": "A", "score": 0}}
  ]
}}

STRICT RULES:

- Include every candidate ID exactly once.
- Do not add candidates.
- Do not remove candidates.
- Score must be an integer from 0 to 100.
- No explanations.
- No markdown.
- No extra fields.

CANDIDATES:

{json.dumps(
    candidate_data,
    ensure_ascii=False,
    separators=(",", ":")
)}
""".strip()

    try:
       response = ollama_generate_reranker(
    prompt,
    temperature=0.0,
    num_predict=220,
)
    except Exception as e:
        print(
            "GLOBAL RERANKER BATCH ERROR:",
            e
        )
        return {}

    print(
        "GLOBAL RERANKER RAW RESPONSE:",
        response
    )

    parsed = _extract_json(response)

    if not _validate_batch_response(
        parsed,
        candidate_ids,
    ):
        print(
            "GLOBAL RERANKER INVALID BATCH RESPONSE"
        )
        return {}

    scores = {}

    for result in parsed["results"]:
        scores[result["id"]] = normalize_score(
            result["score"]
        )

    return scores


def apply_fallback(
    candidates: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:

    results = []

    for candidate in candidates:

        item = dict(candidate["item"])

        item["global_semantic_score"] = (
            candidate["existing_score"]
        )

        item["global_rerank_status"] = "fallback"

        results.append(item)

    results.sort(
        key=lambda x: normalize_score(
            x.get(
                "global_semantic_score",
                0
            )
        ),
        reverse=True,
    )

    return results


def global_ollama_rerank(
    items: List[Dict[str, Any]],
    top_k: int = GLOBAL_RERANK_MAX_CANDIDATES,
    compact: bool = True,
) -> List[Dict[str, Any]]:
    
    if not items:
        return []

    limit = min(
        top_k,
        GLOBAL_RERANK_MAX_CANDIDATES,
    )

    candidates = []

    candidate_letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"

    for index, item in enumerate(
        items[:limit]
    ):

        candidate_id = (
            candidate_letters[index]
            if index < len(candidate_letters)
            else f"C{index + 1}"
        )

        candidates.append(
            {
                "index": index,
                "item": item,
                "existing_score": get_existing_score(
                    item
                ),
                "candidate": build_global_candidate(
                    item,
                    candidate_id,
                ),
            }
        )

    if not candidates:
        return []

    query = str(
        items[0].get("query")
        or items[0].get("search_query")
        or ""
    )[:500]

    print(
        "\nGLOBAL RERANKER STARTED"
    )

    print(
        "GLOBAL RERANKER CANDIDATES:",
        len(candidates)
    )

    all_scores = {}

    total_batches = (
        len(candidates)
        + GLOBAL_RERANK_BATCH_SIZE
        - 1
    ) // GLOBAL_RERANK_BATCH_SIZE

    for start in range(
        0,
        len(candidates),
        GLOBAL_RERANK_BATCH_SIZE,
    ):

        batch = candidates[
            start:
            start + GLOBAL_RERANK_BATCH_SIZE
        ]

        batch_number = (
            start
            // GLOBAL_RERANK_BATCH_SIZE
        ) + 1

        print(
            f"\nGLOBAL RERANKER BATCH "
            f"{batch_number}/{total_batches}"
        )

        print(
            "GLOBAL RERANKER BATCH CANDIDATES:"
        )

        for candidate in batch:

            print(
                candidate["candidate"]["id"],
                candidate["candidate"]["title"]
            )

        batch_scores = _score_batch(
    query,
    batch,
    compact=compact,
)

        if not batch_scores:

            print(
                "GLOBAL RERANKER BATCH FAILED"
            )

            continue

        all_scores.update(
            batch_scores
        )

    if len(all_scores) != len(candidates):

        print(
            "GLOBAL RERANKER INCOMPLETE:"
            f" {len(all_scores)}/{len(candidates)}"
        )

        return apply_fallback(
            candidates
        )

    results = []

    for candidate in candidates:

        candidate_id = (
            candidate["candidate"]["id"]
        )

        ollama_score = normalize_score(
            all_scores.get(
                candidate_id,
                0
            )
        )

        deterministic_score = normalize_score(
            candidate["existing_score"]
        )

        final_score = (
            deterministic_score * 0.40
            + ollama_score * 0.60
        )

        item = dict(
            candidate["item"]
        )

        item["global_semantic_score"] = (
            ollama_score
        )

        item["global_deterministic_score"] = (
            deterministic_score
        )

        item["global_final_score"] = (
            final_score
        )

        item["global_rerank_status"] = (
            "success"
        )

        results.append(item)

    results.sort(
        key=lambda x: normalize_score(
            x.get(
                "global_final_score",
                0
            )
        ),
        reverse=True,
    )

    print(
        "\nGLOBAL RANKING VALIDATION"
    )

    for position, item in enumerate(
        results,
        start=1,
    ):

        print(
            f"{position}. "
            f"{str(item.get('title') or item.get('name') or '')[:100]}"
        )

        print(
            "   Deterministic:",
            round(
                normalize_score(
                    item.get(
                        "global_deterministic_score",
                        0
                    )
                ),
                2,
            )
        )

        print(
            "   Ollama:",
            round(
                normalize_score(
                    item.get(
                        "global_semantic_score",
                        0
                    )
                ),
                2,
            )
        )

        print(
            "   Final:",
            round(
                normalize_score(
                    item.get(
                        "global_final_score",
                        0
                    )
                ),
                2,
            )
        )

    return results[:limit]
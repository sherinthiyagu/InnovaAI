import json
import os
import re
import time
from typing import Any

import httpx
from dotenv import load_dotenv

load_dotenv()


# =========================================================
# CONFIG
# =========================================================

OLLAMA_URL = os.getenv(
    "OLLAMA_URL",
    "http://127.0.0.1:11434"
).rstrip("/")

OLLAMA_MODEL = os.getenv(
    "OLLAMA_MODEL",
    "qwen3:4b"
)

OLLAMA_TIMEOUT = float(
    os.getenv(
        "OLLAMA_TIMEOUT",
        "1800"
    )
)

OLLAMA_MAX_RETRIES = int(
    os.getenv(
        "OLLAMA_MAX_RETRIES",
        "1"
    )
)

OLLAMA_RETRY_DELAY = float(
    os.getenv(
        "OLLAMA_RETRY_DELAY",
        "2"
    )
)

# Smaller batches = faster and more reliable
OLLAMA_BATCH_SIZE = int(
    os.getenv(
        "OLLAMA_BATCH_SIZE",
        "8"
    )
)


# =========================================================
# JSON EXTRACTION
# =========================================================

def _extract_json(
    text: str
) -> Any | None:

    if not text:
        return None

    text = text.strip()

    # -----------------------------------------------------
    # Direct JSON
    # -----------------------------------------------------

    try:
        return json.loads(text)

    except json.JSONDecodeError:
        pass

    # -----------------------------------------------------
    # ```json ... ```
    # -----------------------------------------------------

    match = re.search(
        r"```json\s*(.*?)\s*```",
        text,
        re.DOTALL | re.IGNORECASE
    )

    if match:

        try:
            return json.loads(
                match.group(1)
            )

        except json.JSONDecodeError:
            pass

    # -----------------------------------------------------
    # Generic code block
    # -----------------------------------------------------

    match = re.search(
        r"```\s*(.*?)\s*```",
        text,
        re.DOTALL
    )

    if match:

        try:
            return json.loads(
                match.group(1)
            )

        except json.JSONDecodeError:
            pass

    # -----------------------------------------------------
    # JSON object
    # -----------------------------------------------------

    start = text.find("{")
    end = text.rfind("}")

    if (
        start != -1
        and end != -1
        and end > start
    ):

        try:
            return json.loads(
                text[start:end + 1]
            )

        except json.JSONDecodeError:
            pass

    # -----------------------------------------------------
    # JSON array
    # -----------------------------------------------------

    start = text.find("[")
    end = text.rfind("]")

    if (
        start != -1
        and end != -1
        and end > start
    ):

        try:
            return json.loads(
                text[start:end + 1]
            )

        except json.JSONDecodeError:
            pass

    return None


# =========================================================
# GENERIC OLLAMA REQUEST
# =========================================================

def _ollama_request(
    prompt: str,
    temperature: float = 0.0,
    num_predict: int = 256,
    request_name: str = "OLLAMA",
    num_ctx: int | None = None
) -> str | None:

    payload = {
        "model": OLLAMA_MODEL,
        "prompt": prompt,
        "stream": False,
        "think": False,
        "format": "json",
        "keep_alive": "10m",
        "options": {
            "temperature": temperature,
            "num_predict": num_predict
        }
    }

    if num_ctx:
        payload["options"]["num_ctx"] = num_ctx

    for attempt in range(
        1,
        OLLAMA_MAX_RETRIES + 1
    ):

        start_time = None

        try:

            print(
                f"\n{request_name} REQUEST "
                f"{attempt}/{OLLAMA_MAX_RETRIES}"
            )

            print(
                f"{request_name} PROMPT LENGTH:",
                len(prompt)
            )

            print(
                f"{request_name} CONFIGURED TIMEOUT:",
                OLLAMA_TIMEOUT
            )

            print(
                f"{request_name} MODEL:",
                OLLAMA_MODEL
            )

            start_time = time.perf_counter()

            response = httpx.post(
                f"{OLLAMA_URL}/api/generate",
                json=payload,
                timeout=httpx.Timeout(
                    OLLAMA_TIMEOUT,
                    connect=30.0
                )
            )

            elapsed = (
                time.perf_counter()
                - start_time
            )

            print(
                f"{request_name} TIME:",
                f"{elapsed:.2f} seconds"
            )

            print(
                f"{request_name} HTTP STATUS:",
                response.status_code
            )

            if response.status_code == 404:

                print(
                    f"{request_name} 404 ERROR"
                )

                return None

            response.raise_for_status()

            data = response.json()

            _ec = data.get("eval_count")
            _ed = data.get("eval_duration")
            if _ec and _ed:
                print(
                    f"{request_name} OUTPUT TOKENS:", _ec,
                    "| SPEED:", round(_ec / (_ed / 1e9), 2), "tok/s",
                    "| PROMPT TOKENS:", data.get("prompt_eval_count")
                )

            result = data.get(
                "response"
            )

            if result:

                return result

            print(
                f"{request_name} EMPTY RESPONSE"
            )

            print(
                f"{request_name} RAW DATA:",
                data
            )

        except httpx.TimeoutException:

            if start_time is not None:

                elapsed = (
                    time.perf_counter()
                    - start_time
                )

                print(
                    f"{request_name} TIMEOUT AFTER: "
                    f"{elapsed:.2f} seconds"
                )

            print(
                f"{request_name} TIMEOUT"
            )

            print(
                f"{request_name} CONFIGURED TIMEOUT:",
                OLLAMA_TIMEOUT
            )

        except httpx.HTTPError as e:

            print(
                f"{request_name} HTTP ERROR:",
                e
            )

        except ValueError as e:

            print(
                f"{request_name} RESPONSE PARSE ERROR:",
                e
            )

        # -------------------------------------------------
        # RETRY
        # -------------------------------------------------

        if attempt < OLLAMA_MAX_RETRIES:

            wait_time = (
                OLLAMA_RETRY_DELAY
                * attempt
            )

            print(
                f"{request_name} RETRYING "
                f"AFTER {wait_time} SECONDS"
            )

            time.sleep(
                wait_time
            )

    return None
# =========================================================
# NORMAL OLLAMA GENERATE
# =========================================================

def ollama_generate(
    prompt: str,
    temperature: float = 0.0,
    num_ctx: int | None = None,
) -> str | None:

    return _ollama_request(
        prompt=prompt,
        temperature=temperature,
        num_predict=800,
        request_name="OLLAMA",
        num_ctx=num_ctx
    )


def ollama_generate_custom(
    prompt: str,
    num_predict: int = 300,
    num_ctx: int = 2048,
    temperature: float = 0.0,
    request_name: str = "OLLAMA TOOL",
) -> str | None:
    """Short JSON generation for summaries and comparisons."""

    return _ollama_request(
        prompt=prompt,
        temperature=temperature,
        num_predict=num_predict,
        request_name=request_name,
        num_ctx=num_ctx
    )


# =========================================================
# GLOBAL RERANKER GENERATE
# =========================================================

def ollama_generate_reranker(
    prompt: str,
    temperature: float = 0.0,
    num_predict: int = 180,
) -> str | None:

    return _ollama_request(
        prompt=prompt,
        temperature=temperature,
        num_predict=num_predict,
        request_name="GLOBAL RERANKER OLLAMA"
    )


# =========================================================
# SINGLE BATCH CLASSIFIER
# =========================================================

def classify_research_results_batch(
    query: str,
    results: list[dict[str, Any]],
) -> list[dict[str, Any]]:

    if not results:
        return []

    records = []

    for index, result in enumerate(results):

        title = result.get("title") or ""
        description = result.get("description") or ""

        records.append({
            "index": index,
            "title": title[:250],
            "description": description[:250],

            # Important for multi-source searching
            "resource_type": (
                result.get("resource_type")
                or result.get("type")
                or result.get("source_type")
                or "unknown"
            ),

            "source": (
                result.get("source")
                or result.get("provider")
                or ""
            )
        })

    prompt = f"""
You are a research-resource relevance classifier.

USER QUERY:
{query}

The results may come from different sources and may represent
different types of research resources.

A resource may be:

- Research paper
- Academic publication
- Dataset
- Machine learning model
- GitHub repository
- Software project
- Research data
- Scientific record
- Other research resource

For EACH resource, evaluate DIRECT usefulness and semantic relevance
to the user's actual research intent.

Evaluate these dimensions:

1. Domain or subject
2. Research problem
3. Task or objective
4. Application or context
5. Method or technology
6. Target entity
7. Resource type
8. Practical usefulness

IMPORTANT:

The actual research problem and intended task are much more important
than simple keyword overlap.

Do NOT rank resources highly just because they share:

- Keywords
- Technology
- Method
- General domain

TASK MATCHING IS CRITICAL:

Identify the PRIMARY research task of the USER QUERY and the PRIMARY
research task of each resource.

Different research tasks must NOT be treated as equivalent merely
because they are related.

Examples:

- Student performance prediction ≠ Student dropout prediction
- Student performance prediction ≠ Student admission prediction
- Disease detection ≠ Disease classification
- Detection ≠ Prediction
- Prediction ≠ Forecasting
- Classification ≠ Identification
- Segmentation ≠ Detection
- Recognition ≠ Identification

If the resource solves a substantially different primary task,
reduce its relevance score even when the domain and technology match.

A resource should receive 90+ ONLY when its:

- Primary domain/application
- Research problem
- Primary task/objective

are the same or highly compatible with the user's query.

Shared machine-learning methods, algorithms, datasets, or technologies
must NOT compensate for a substantially different research problem
or primary task.

For example, if the USER QUERY is about student performance prediction,
a paper about student dropout prediction is related to the education
domain but solves a different primary problem and therefore should NOT
receive 90+.

Consider different tasks strongly related only when the resource
directly supports the user's specific research objective.

Consider different tasks strongly related only when they genuinely
support the user's research objective.

RESOURCE TYPE RULES:

For a PAPER:
Evaluate whether its research problem directly addresses the query.

For a DATASET:
Evaluate whether it can realistically support training, testing,
evaluation, or research related to the query.

For a MODEL:
Evaluate whether it can directly contribute to solving the query.

For a REPOSITORY or SOFTWARE PROJECT:
Evaluate whether it provides a useful implementation, algorithm,
system, framework, or tool for the query.

Do not automatically prefer papers over datasets or repositories.

A dataset may be highly relevant when the user's goal requires data.

A repository may be highly relevant when it directly implements
the required solution.

SCORING PRIORITY:

First identify from the USER QUERY:

- Primary domain/application
- Primary research problem
- Primary task/objective
- Target entity
- Application/context

Then identify the same aspects from each RESOURCE.

Compare the USER QUERY and RESOURCE semantically.

PRIORITY:

Research problem and primary task are the strongest signals.
Domain/application and target entity are also very important.
Application/context provides additional evidence.
Method/technology should be considered only after determining
whether the research problem and task are relevant.

A resource with the same domain but a substantially different
research problem should not receive an extremely high score.

A resource with the same research problem but a substantially
different primary task should also have its score reduced.

Shared keywords, algorithms, technologies, or general subject
areas must not compensate for a different research problem.

A score of 90-100 should be reserved for resources whose primary
research problem, primary task, and domain/application are the
same or highly compatible with the USER QUERY.

Use lower scores when important aspects differ.

Use the complete 0-100 range and score each resource independently.

Do not use any predefined topic, example, keyword list, or
hardcoded domain. Determine relevance entirely from the
USER QUERY and the supplied RESOURCE information.

DOMAIN GATE:

Determine the primary domain/application of the USER QUERY and
the primary domain/application of each RESOURCE.

If they are clearly different domains or application areas,
the resource must NOT receive a high relevance score merely because
it shares a task, method, technology, or general concept.

When the primary domain is clearly different, the score should
normally be below 60.

Shared concepts such as prediction, detection, classification,
early warning, machine learning, deep learning, or AI do not
override a clear domain mismatch.

Only allow a higher score for a cross-domain resource when the
resource provides direct and practical transferable value to the
specific research objective.

Domain relevance must be determined from the actual meaning and
context of the USER QUERY and RESOURCE, not from keyword overlap.

IMPORTANT:

- Score every resource independently.
- Use the complete score range.
- Do not give all resources similar scores.
- Do not invent missing information.
- Use only the supplied information.
- A title alone may provide limited evidence, so avoid unjustified
  extremely high scores when metadata is sparse.

OUTPUT:

Return ONLY valid JSON.

Return exactly {len(records)} objects.

Required format:

{{
  "results": [
    {{"index": 0, "score": 0}}
  ]
}}

STRICT RULES:

- Every input index exactly once.
- No missing indexes.
- No duplicate indexes.
- score must be an integer from 0 to 100.
- No explanations.
- No markdown.
- No extra text.

RESULTS:
{json.dumps(records, ensure_ascii=False)}
"""

    response = ollama_generate(
        prompt,
        temperature=0.0
    )

    # -----------------------------------------------------
    # FALLBACK
    # -----------------------------------------------------

    if not response:

        return [
            {
                "index": record["index"],
                "relevant": False,
                "score": 0,
                "reason": "Ollama unavailable"
            }
            for record in records
        ]

    # -----------------------------------------------------
    # PARSE
    # -----------------------------------------------------

    parsed = _extract_json(
        response
    )

    if not isinstance(parsed, dict):

        return [
            {
                "index": record["index"],
                "relevant": False,
                "score": 0,
                "reason": "Invalid Ollama response"
            }
            for record in records
        ]

    classifications = parsed.get(
        "results",
        []
    )

    if not isinstance(
        classifications,
        list
    ):

        classifications = []

    classification_map = {}

    for item in classifications:

        if not isinstance(item, dict):
            continue

        try:
            index = int(
                item.get("index")
            )

        except (
            TypeError,
            ValueError
        ):
            continue

        try:
            score = int(
                item.get("score", 0)
            )

        except (
            TypeError,
            ValueError
        ):
            score = 0

        score = max(
            0,
            min(100, score)
        )

        classification_map[index] = {
            "index": index,
            "relevant": score >= 60,
            "score": score,
            "reason": ""
        }

    # -----------------------------------------------------
    # GUARANTEE ALL RESULTS
    # -----------------------------------------------------

    final = []

    for record in records:

        index = record["index"]

        classification = (
            classification_map.get(index)
        )

        if classification is None:

            classification = {
                "index": index,
                "relevant": False,
                "score": 0,
                "reason": "Missing Ollama classification"
            }

        final.append(classification)

    return final


# =========================================================
# BATCH PROCESSOR
# =========================================================

def classify_research_results(
    query: str,
    results: list[dict[str, Any]],
    batch_size: int = OLLAMA_BATCH_SIZE,
) -> list[dict[str, Any]]:

    if not results:
        return []

    if batch_size <= 0:
        batch_size = 8

    all_classifications = []

    total = len(results)

    for start in range(
        0,
        total,
        batch_size
    ):

        batch = results[
            start:
            start + batch_size
        ]

        batch_number = (
            start // batch_size
        ) + 1

        total_batches = (
            total
            + batch_size
            - 1
        ) // batch_size

        print(
            f"\nOLLAMA BATCH "
            f"{batch_number}/{total_batches}"
        )

        classifications = (
            classify_research_results_batch(
                query,
                batch
            )
        )

        for classification in classifications:

            local_index = classification.get(
                "index",
                -1
            )

            if local_index < 0:
                continue

            classification["index"] = (
                start
                + local_index
            )

        all_classifications.extend(
            classifications
        )

    print(
        "\nOLLAMA BATCH CLASSIFICATION "
        "COMPLETED:",
        len(all_classifications)
    )

    return all_classifications
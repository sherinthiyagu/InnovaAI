import os
import re

import httpx
from dotenv import load_dotenv

from services.global_reranker import global_ollama_rerank as original_global_ollama_rerank

load_dotenv()


# =========================================================
# CONFIG
# =========================================================

HUGGINGFACE_API_URL = (
    "https://huggingface.co/api/datasets"
)

HUGGINGFACE_TOKEN = os.getenv(
    "HUGGINGFACE_TOKEN"
)

# Maximum unique datasets collected from HF
RAW_RESULTS = 50

# Deterministic relevance threshold
SEMANTIC_MIN_SCORE = 40

# Maximum candidates sent to Ollama
OLLAMA_RESULTS = 15

# Maximum results returned to user
FINAL_RESULTS = 10

# Maximum discovery queries
DISCOVERY_QUERY_LIMIT = 12


# =========================================================
# TOKENIZE
# =========================================================

def tokenize(text):
    """
    Dynamic tokenizer.

    Handles:
    - normal words
    - underscores
    - hyphens
    - CamelCase
    - PascalCase
    - acronyms
    - numbers

    No hardcoded topics.
    No stop-word list.
    """

    if not text:
        return []

    text = str(text)

    # Split:
    # cropDisease -> crop Disease
    text = re.sub(
        r"([a-z0-9])([A-Z])",
        r"\1 \2",
        text
    )

    # Split:
    # XAIModel -> XAI Model
    text = re.sub(
        r"([A-Z]+)([A-Z][a-z])",
        r"\1 \2",
        text
    )

    # Treat separators as spaces
    text = text.replace("_", " ")
    text = text.replace("-", " ")

    # Remove punctuation
    text = re.sub(
        r"[^a-zA-Z0-9\s]",
        " ",
        text
    )

    # Normalize whitespace
    text = re.sub(
        r"\s+",
        " ",
        text
    )

    return re.findall(
        r"\b[a-z0-9]+\b",
        text.lower()
    )


# =========================================================
# NORMALIZE QUERY
# =========================================================

def normalize_query(query):
    """
    Convert incoming query into a list of
    non-empty strings.

    No topic-specific logic.
    No stop words.
    """

    if isinstance(query, str):

        query = query.strip()

        if not query:
            return []

        return [query]

    if isinstance(query, (list, tuple)):

        phrases = []

        for phrase in query:

            if not isinstance(
                phrase,
                str
            ):
                continue

            phrase = phrase.strip()

            if phrase:
                phrases.append(
                    phrase
                )

        return phrases

    return []


# =========================================================
# TOKENIZE QUERY
# =========================================================

def tokenize_query(text):
    """
    Extract query words structurally.

    No hardcoded stop-word list.
    """

    return re.findall(
        r"\b[a-zA-Z][a-zA-Z0-9-]*\b",
        str(text or "").lower()
    )


# =========================================================
# BUILD ADAPTIVE DISCOVERY QUERIES
# =========================================================

def build_discovery_queries(phrases):

    full_query = " ".join(
        phrase.strip()
        for phrase in phrases
        if isinstance(phrase, str) and phrase.strip()
    ).strip()

    if not full_query:
        return []

    words = tokenize_query(full_query)

    if not words:
        return []

    queries = []
    seen = set()

    def add_query(query):
        query = query.strip()
        normalized = query.lower()

        if query and normalized not in seen:
            seen.add(normalized)
            queries.append(query)

    # 1. Original research phrase
    add_query(full_query)

    # 2. Three-word combinations
    for size in (3, 2):
        for start in range(len(words) - size + 1):
            add_query(" ".join(words[start:start + size]))

    # 3. Individual terms as fallback
    for word in words:
        add_query(word)

    return queries[:DISCOVERY_QUERY_LIMIT]

# =========================================================
# BUILD RELEVANCE TEXT
# =========================================================

def build_relevance_text(dataset):

    metadata_parts = []

    # =====================================================
    # DESCRIPTION
    # =====================================================

    description = (
        dataset.get(
            "description",
            ""
        )
        or ""
    ).strip()

    if description:
        metadata_parts.append(
            description
        )

    # =====================================================
    # TAGS
    # =====================================================

    tags = dataset.get(
        "tags",
        []
    )

    if isinstance(tags, list):

        tag_values = []

        for tag in tags:

            if tag is None:
                continue

            tag_text = str(
                tag
            ).strip()

            if tag_text:
                tag_values.append(
                    tag_text
                )

        if tag_values:
            metadata_parts.append(
                " ".join(tag_values)
            )

    elif tags:

        tag_text = str(
            tags
        ).strip()

        if tag_text:
            metadata_parts.append(
                tag_text
            )

    # =====================================================
    # OPTIONAL HF METADATA
    # =====================================================

    metadata_fields = (
        "pipeline_tag",
        "library_name",
        "task_categories",
        "task_ids",
        "language",
        "languages",
        "size_categories",
    )

    for field in metadata_fields:

        value = dataset.get(
            field
        )

        if value is None:
            continue

        if isinstance(
            value,
            list
        ):

            values = []

            for item in value:

                if item is None:
                    continue

                item_text = str(
                    item
                ).strip()

                if item_text:
                    values.append(
                        item_text
                    )

            if values:
                metadata_parts.append(
                    " ".join(values)
                )

        elif isinstance(
            value,
            dict
        ):

            values = []

            for key, item in value.items():

                key_text = str(
                    key
                ).strip()

                item_text = str(
                    item
                ).strip()

                if key_text:
                    values.append(
                        key_text
                    )

                if item_text:
                    values.append(
                        item_text
                    )

            if values:
                metadata_parts.append(
                    " ".join(values)
                )

        else:

            value_text = str(
                value
            ).strip()

            if value_text:
                metadata_parts.append(
                    value_text
                )

    return " ".join(
        part
        for part in metadata_parts
        if part
    ).strip()


# =========================================================
# HUGGING FACE DETERMINISTIC RELEVANCE
# =========================================================

def calculate_huggingface_relevance(
    query,
    title="",
    description="",
    metadata=""
):

    if isinstance(
        query,
        list
    ):
        query = " ".join(
            str(x)
            for x in query
        )

    query = str(
        query or ""
    ).strip()

    title = str(
        title or ""
    ).strip()

    description = str(
        description or ""
    ).strip()

    metadata = str(
        metadata or ""
    ).strip()

    if not query:
        return 0.0

    query_tokens = tokenize(
        query
    )

    if not query_tokens:
        return 0.0

    title_tokens = tokenize(
        title
    )

    description_tokens = tokenize(
        description
    )

    metadata_tokens = tokenize(
        metadata
    )

    query_set = set(
        query_tokens
    )

    title_set = set(
        title_tokens
    )

    description_set = set(
        description_tokens
    )

    metadata_set = set(
        metadata_tokens
    )

    # =====================================================
    # TOKEN MATCHES
    # =====================================================

    title_matches = (
        query_set & title_set
    )

    description_matches = (
        query_set & description_set
    )

    metadata_matches = (
        query_set & metadata_set
    )

    # =====================================================
    # TITLE COVERAGE
    # =====================================================

    title_score = (
        len(title_matches)
        / len(query_set)
    ) * 100

    # =====================================================
    # DESCRIPTION COVERAGE
    # =====================================================

    description_score = (
        len(description_matches)
        / len(query_set)
    ) * 100

    # =====================================================
    # COMBINED COVERAGE
    # =====================================================

    combined_tokens = (
        title_set
        | description_set
        | metadata_set
    )

    combined_matches = (
        query_set & combined_tokens
    )

    combined_score = (
        len(combined_matches)
        / len(query_set)
    ) * 100

    # =====================================================
    # PHRASE MATCH
    # =====================================================

    phrase_score = 0.0

    search_texts = (
        title_tokens,
        description_tokens
    )

    max_phrase_length = min(
        4,
        len(query_tokens)
    )

    for length in range(
        max_phrase_length,
        1,
        -1
    ):

        found = False

        for start in range(
            len(query_tokens)
            - length
            + 1
        ):

            phrase = query_tokens[
                start:start + length
            ]

            for source_tokens in search_texts:

                if len(source_tokens) < length:
                    continue

                for pos in range(
                    len(source_tokens)
                    - length
                    + 1
                ):

                    if (
                        source_tokens[
                            pos:pos + length
                        ]
                        == phrase
                    ):

                        phrase_score = (
                            length
                            / len(query_tokens)
                        ) * 100

                        found = True
                        break

                if found:
                    break

            if found:
                break

        if found:
            break

    # =====================================================
    # TITLE SUPPORT
    # =====================================================

    title_bonus = 0.0

    matched_title_tokens = len(
        title_matches
    )

    if matched_title_tokens >= 2:
        title_bonus += 10

    if matched_title_tokens >= 3:
        title_bonus += 10

    # =====================================================
    # DESCRIPTION SUPPORT
    # =====================================================

    description_bonus = 0.0

    if len(
        description_matches
    ) >= 2:
        description_bonus += 5

    if len(
        description_matches
    ) >= 3:
        description_bonus += 5

    # =====================================================
    # FINAL SCORE
    # =====================================================

    score = (
        title_score * 0.40
        + combined_score * 0.25
        + description_score * 0.20
        + phrase_score * 0.10
        + title_bonus
        + description_bonus
    )

    return round(
        max(
            0.0,
            min(
                100.0,
                score
            )
        ),
        2
    )


# =========================================================
# SEARCH HUGGING FACE
# =========================================================

def search_huggingface(
    query,
    max_results=FINAL_RESULTS,
    skip_semantic_filter=False
):

    # =====================================================
    # NORMALIZE
    # =====================================================

    phrases = normalize_query(
        query
    )

    if not phrases:

        print(
            "HUGGING FACE EMPTY QUERY"
        )

        return []

    original_query = " ".join(
        phrases
    ).strip()

    print(
        "\nHUGGING FACE ORIGINAL QUERY:",
        original_query
    )

    # =====================================================
    # DISCOVERY QUERIES
    # =====================================================

    discovery_queries = (
        build_discovery_queries(
            phrases
        )
    )

    print(
        "\nHUGGING FACE DISCOVERY QUERIES:",
        discovery_queries
    )

    if not discovery_queries:

        print(
            "HUGGING FACE EMPTY DISCOVERY QUERIES"
        )

        return []

    # =====================================================
    # HEADERS
    # =====================================================

    headers = {
        "Accept": "application/json"
    }

    if HUGGINGFACE_TOKEN:

        headers[
            "Authorization"
        ] = (
            f"Bearer {HUGGINGFACE_TOKEN}"
        )

    # =====================================================
    # COLLECT UNIQUE DATASETS
    # =====================================================

    datasets = []
    seen_ids = set()

    try:

        with httpx.Client(
            headers=headers,
            timeout=15
        ) as client:

            for discovery_query in discovery_queries:

                if len(datasets) >= RAW_RESULTS:
                    break

                params = {
                    "search": discovery_query,
                    "limit": RAW_RESULTS,
                    "full": "true"
                }

                try:

                    response = client.get(
                        HUGGINGFACE_API_URL,
                        params=params
                    )

                    print(
                        "\nHUGGING FACE STATUS:",
                        response.status_code
                    )

                    print(
                        "HUGGING FACE DISCOVERY QUERY:",
                        discovery_query
                    )

                    if response.status_code == 429:

                        print(
                            "HUGGING FACE RATE LIMIT"
                        )

                        continue

                    if response.status_code == 403:

                        print(
                            "HUGGING FACE FORBIDDEN / RATE LIMIT"
                        )

                        continue

                    response.raise_for_status()

                except httpx.TimeoutException:

                    print(
                        "HUGGING FACE TIMEOUT:",
                        discovery_query
                    )

                    continue

                except httpx.HTTPError as e:

                    print(
                        "HUGGING FACE ERROR:",
                        discovery_query,
                        e
                    )

                    continue

                # =================================================
                # JSON
                # =================================================

                try:

                    data = response.json()

                except ValueError:

                    print(
                        "HUGGING FACE INVALID JSON"
                    )

                    continue

                if not isinstance(
                    data,
                    list
                ):
                    continue

                print(
                    "HUGGING FACE DISCOVERY COUNT:",
                    len(data)
                )

                # =================================================
                # MERGE UNIQUE
                # =================================================

                for dataset in data:

                    if not isinstance(
                        dataset,
                        dict
                    ):
                        continue

                    dataset_id = (
                        dataset.get(
                            "id",
                            ""
                        )
                        or ""
                    ).strip()

                    if not dataset_id:
                        continue

                    if dataset_id in seen_ids:
                        continue

                    seen_ids.add(
                        dataset_id
                    )

                    datasets.append(
                        dataset
                    )

                    if len(datasets) >= RAW_RESULTS:
                        break

    except Exception as e:

        print(
            "HUGGING FACE CLIENT ERROR:",
            e
        )

    # =====================================================
    # RAW COUNT
    # =====================================================

    print(
        "\nHUGGING FACE RAW RESULT COUNT:",
        len(datasets)
    )

    if not datasets:

        print(
            "HUGGING FACE RETURNED NO CANDIDATES"
        )

        return []

    # =====================================================
    # SCORE ALL DATASETS
    # =====================================================

    results = []

    for dataset in datasets:

        title = (
            dataset.get(
                "id",
                ""
            )
            or ""
        ).strip()

        if not title:
            continue

        description = (
            dataset.get(
                "description",
                ""
            )
            or ""
        ).strip()

        relevance_text = (
            build_relevance_text(
                dataset
            )
        )

        try:

            relevance_score = (
                calculate_huggingface_relevance(
                    phrases,
                    title=title,
                    description=description,
                    metadata=relevance_text
                )
            )

        except Exception as e:

            print(
                "HUGGING FACE RANKING ERROR:",
                title,
                e
            )

            relevance_score = 0.0

        relevance_score = float(
            relevance_score
        )

        print(
            "HUGGING FACE CANDIDATE:",
            title,
            "score=",
            relevance_score
        )

        # =================================================
        # BUILD RESULT FIRST
        # =================================================

        result = {
            "source": "huggingface",

            "title": title,
             "query": original_query,

    "search_query": original_query,

            "description": description,

            "url": (
                "https://huggingface.co/datasets/"
                + title
            ),

            "tags": dataset.get(
                "tags",
                []
            ),

            "downloads": dataset.get(
                "downloads",
                0
            ),

            "likes": dataset.get(
                "likes",
                0
            ),

            "last_modified": dataset.get(
                "lastModified"
            ),

            "relevance_score": relevance_score
        }

        # =================================================
        # MARK THRESHOLD STATUS
        # =================================================

        result[
            "_below_threshold"
        ] = (
            relevance_score
            < SEMANTIC_MIN_SCORE
        )

        results.append(
            result
        )

    # =====================================================
    # RESULT COUNT
    # =====================================================

    print(
        "\nHUGGING FACE SCORED RESULTS:",
        len(results)
    )

    if not results:
        return []

    # =====================================================
    # SORT ALL RESULTS
    # =====================================================

    results.sort(
        key=lambda item: float(
            item.get(
                "relevance_score",
                0
            )
        ),
        reverse=True
    )

    # =====================================================
    # SELECT CANDIDATES
    #
    # Strong candidates >= 40 first.
    #
    # If fewer than 15 pass the threshold,
    # fill remaining slots with the next
    # highest-scoring candidates.
    #
    # This prevents HF from stopping at
    # 2 or 3 candidates before Ollama.
    # =====================================================

    if skip_semantic_filter:

        ollama_results = results[
            :OLLAMA_RESULTS
        ]

    else:

        above_threshold = [
            item
            for item in results
            if not item.get(
                "_below_threshold",
                False
            )
        ]

        below_threshold = [
            item
            for item in results
            if item.get(
                "_below_threshold",
                False
            )
        ]

        above_threshold.sort(
            key=lambda item: float(
                item.get(
                    "relevance_score",
                    0
                )
            ),
            reverse=True
        )

        below_threshold.sort(
            key=lambda item: float(
                item.get(
                    "relevance_score",
                    0
                )
            ),
            reverse=True
        )

        ollama_results = (
            above_threshold
            + below_threshold
        )[:OLLAMA_RESULTS]

    print(
        "\nHUGGING FACE RESULTS SELECTED "
        "FOR GLOBAL RERANKER:",
        len(ollama_results)
    )

    if not ollama_results:
        return []

        # =====================================================
    # MASTER SEARCH: SKIP SOURCE-LEVEL OLLAMA
    # =====================================================

    if skip_semantic_filter:

        for result in ollama_results:
            result.pop("_below_threshold", None)

        ollama_results.sort(
            key=lambda item: float(
                item.get("relevance_score", 0) or 0
            ),
            reverse=True
        )

        print(
            "HUGGING FACE SOURCE OLLAMA SKIPPED"
        )

        return ollama_results[:max_results]
    # =====================================================
    # GLOBAL OLLAMA
    # =====================================================

    print(
        "\nHUGGING FACE STARTING GLOBAL "
        "OLLAMA RERANKING"
    )

    try:

        reranked_results = (
    original_global_ollama_rerank(
        ollama_results,
        top_k=OLLAMA_RESULTS,
        compact=True
    )
)

    except Exception as e:

        print(
            "HUGGING FACE GLOBAL RERANKER ERROR:",
            e
        )

        reranked_results = []

    if reranked_results is None:
        reranked_results = []

    print(
        "HUGGING FACE GLOBAL RERANKER COMPLETED:",
        len(reranked_results)
    )

    # =====================================================
    # OLLAMA UNAVAILABLE
    # =====================================================

    ollama_available = (
        bool(reranked_results)
        and any(
            result.get(
                "global_semantic_score"
            ) is not None
            for result in reranked_results
        )
    )

    print(
        "HUGGING FACE OLLAMA AVAILABLE:",
        ollama_available
    )

    if not ollama_available:

        print(
            "HUGGING FACE GLOBAL RERANKER "
            "UNAVAILABLE - "
            "KEEPING DETERMINISTIC SCORES"
        )

        results = ollama_results

        for result in results:

            deterministic_score = float(
                result.get(
                    "relevance_score",
                    0
                )
            )

            result[
                "semantic_score"
            ] = 0.0

            result[
                "semantic_reason"
            ] = (
                "Global Ollama reranker unavailable"
            )

            result[
                "relevance_score"
            ] = round(
                deterministic_score,
                2
            )

    # =====================================================
    # OLLAMA AVAILABLE
    # =====================================================

    else:

        print(
            "HUGGING FACE USING OLLAMA "
            "SEMANTIC SCORES"
        )

        results = reranked_results

        for result in results:

            deterministic_score = float(
                result.get(
                    "global_deterministic_score",
                    result.get(
                        "relevance_score",
                        0
                    )
                )
            )

            global_semantic_score = float(
                result.get(
                    "global_semantic_score",
                    deterministic_score
                )
            )

            # =================================================
            # FINAL SCORE
            # 40% deterministic
            # 60% Ollama
            # =================================================

            final_score = (
                deterministic_score * 0.40
                + global_semantic_score * 0.60
            )

            result[
                "semantic_score"
            ] = round(
                global_semantic_score,
                2
            )

            result[
                "semantic_reason"
            ] = (
                result.get(
                    "global_semantic_reason",
                    ""
                )
                or ""
            )

            result[
                "relevance_score"
            ] = round(
                final_score,
                2
            )

    # =====================================================
    # REMOVE INTERNAL FIELD
    # =====================================================

    for result in results:

        result.pop(
            "_below_threshold",
            None
        )

    # =====================================================
    # FINAL SORT
    # =====================================================

    results.sort(
        key=lambda item: float(
            item.get(
                "relevance_score",
                0
            )
        ),
        reverse=True
    )

    # =====================================================
    # FINAL 10
    # =====================================================

    final_results = results[
        :max_results
    ]

    print(
        "\nHUGGING FACE FINAL RESULTS:",
        len(final_results)
    )

    return final_results


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":

    test_query = (
         "student dropout prediction using machine learning"
    )

    results = search_huggingface(
        test_query,
        max_results=FINAL_RESULTS
    )

    print(
        "\nRESULTS:",
        len(results)
    )

    for index, result in enumerate(
        results,
        1
    ):

        print(
            f"\n{index}. "
            f"{result.get('title', '')}"
        )

        print(
            "Relevance:",
            result.get(
                "relevance_score",
                0
            )
        )

        print(
            "Semantic Score:",
            result.get(
                "semantic_score",
                0
            )
        )

        print(
            "Downloads:",
            result.get(
                "downloads",
                0
            )
        )

        print(
            "URL:",
            result.get(
                "url",
                ""
            )
        )
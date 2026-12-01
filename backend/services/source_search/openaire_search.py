import sys
import httpx

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(
        encoding="utf-8",
        errors="replace"
    )

if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(
        encoding="utf-8",
        errors="replace"
    )

from services.relevance_scorer import calculate_relevance
from services.global_reranker import global_ollama_rerank


# =========================================================
# CONFIG
# =========================================================

OPENAIRE_API_URL = (
    "https://api.openaire.eu"
    "/graph/v3/research-products"
)

RAW_RESULTS = 50
SEMANTIC_MIN_SCORE = 40
OLLAMA_RESULTS = 15
FINAL_RESULTS = 10

DETERMINISTIC_WEIGHT = 0.40
GLOBAL_WEIGHT = 0.60


# =========================================================
# NORMALIZE QUERY
# =========================================================

def normalize_query(query):

    if isinstance(query, str):

        query = query.strip()

        if not query:
            return []

        return [query]

    if isinstance(query, (list, tuple)):

        phrases = []

        for phrase in query:

            if not isinstance(phrase, str):
                continue

            phrase = phrase.strip()

            if phrase:
                phrases.append(phrase)

        return phrases

    return []


# =========================================================
# SAFE TEXT EXTRACTION
# =========================================================

def extract_text(value):

    if isinstance(value, str):
        return value.strip()

    if isinstance(value, list):

        parts = []

        for item in value:

            if isinstance(item, str):

                item = item.strip()

                if item:
                    parts.append(item)

            elif isinstance(item, dict):

                text = extract_text(item)

                if text:
                    parts.append(text)

        return " ".join(parts)

    if isinstance(value, dict):

        for key in (
            "value",
            "text",
            "name",
            "label",
            "title"
        ):

            item = value.get(key)

            if isinstance(item, str):

                item = item.strip()

                if item:
                    return item

    return ""


# =========================================================
# EXTRACT TITLE
# =========================================================

def extract_title(item):

    for key in (
        "title",
        "mainTitle",
        "name"
    ):

        title = extract_text(
            item.get(key)
        )

        if title:
            return title

    metadata = item.get(
        "metadata",
        {}
    )

    if isinstance(metadata, dict):

        title = extract_text(
            metadata.get("title")
        )

        if title:
            return title

    return ""


# =========================================================
# EXTRACT DESCRIPTION
# =========================================================

def extract_description(item):

    for key in (
        "abstract",
        "description",
        "summary"
    ):

        description = extract_text(
            item.get(key)
        )

        if description:
            return description

    metadata = item.get(
        "metadata",
        {}
    )

    if isinstance(metadata, dict):

        for key in (
            "abstract",
            "description",
            "summary"
        ):

            description = extract_text(
                metadata.get(key)
            )

            if description:
                return description

    return ""


# =========================================================
# EXTRACT AUTHORS
# =========================================================

def extract_authors(item):

    authors = (
        item.get("authors")
        or item.get("author")
        or []
    )

    if not isinstance(authors, list):
        return []

    extracted_authors = []

    for author in authors:

        if isinstance(author, str):

            author = author.strip()

            if author:

                extracted_authors.append(
                    {
                        "name": author
                    }
                )

            continue

        if not isinstance(author, dict):
            continue

        name = ""

        for key in (
            "fullName",
            "name",
            "displayName"
        ):

            value = author.get(key)

            if isinstance(value, str):

                value = value.strip()

                if value:

                    name = value

                    break

        if not name:

            first_name = (
                author.get("firstName")
                or ""
            )

            last_name = (
                author.get("lastName")
                or ""
            )

            name = (
                f"{first_name} "
                f"{last_name}"
            ).strip()

        if name:

            extracted_authors.append(
                {
                    "name": name
                }
            )

    return extracted_authors


# =========================================================
# EXTRACT URL
# =========================================================

def extract_url(item):

    for key in (
        "url",
        "landingPage",
        "bestLandingPage"
    ):

        value = item.get(key)

        if isinstance(value, str):

            value = value.strip()

            if value:
                return value

        if isinstance(value, dict):

            for url_key in (
                "url",
                "link",
                "value"
            ):

                url = value.get(url_key)

                if isinstance(url, str):

                    url = url.strip()

                    if url:
                        return url

    openaire_id = (
        item.get("id")
        or ""
    )

    if openaire_id:

        return (
            "https://explore.openaire.eu"
            f"/search/publication?pid={openaire_id}"
        )

    return ""


# =========================================================
# EXTRACT DOI
# =========================================================

def extract_doi(item):

    doi = item.get("doi")

    if isinstance(doi, str):

        doi = doi.strip()

        if doi:
            return doi

    ids = item.get(
        "ids",
        {}
    )

    if isinstance(ids, dict):

        doi = ids.get("doi")

        if isinstance(doi, str):

            doi = doi.strip()

            if doi:
                return doi

        if isinstance(doi, list):

            for value in doi:

                if isinstance(value, str):

                    value = value.strip()

                    if value:
                        return value

    return None


# =========================================================
# EXTRACT PUBLICATION DATE
# =========================================================

def extract_published(item):

    for key in (
        "publicationDate",
        "dateOfAcceptance",
        "published",
        "date"
    ):

        value = item.get(key)

        if value:
            return value

    return None


# =========================================================
# EXTRACT TYPE
# =========================================================

def extract_type(item):

    for key in (
        "type",
        "resultType",
        "resourceType"
    ):

        value = item.get(key)

        if isinstance(value, str):

            value = value.strip()

            if value:
                return value

    return "publication"


# =========================================================
# EXTRACT RESULTS SAFELY
# =========================================================

def extract_results(data):

    if not isinstance(data, dict):
        return []

    results = data.get("results")

    if isinstance(results, list):
        return results

    response = data.get("response")

    if isinstance(response, dict):

        results = response.get("results")

        if isinstance(results, list):
            return results

    items = data.get("items")

    if isinstance(items, list):
        return items

    return []


# =========================================================
# SEARCH OPENAIRE
# =========================================================

def search_openaire(
    query,
    max_results=FINAL_RESULTS,
    skip_semantic_filter=False
):

    # =====================================================
    # NORMALIZE QUERY
    # =====================================================

    phrases = normalize_query(query)

    if not phrases:

        print(
            "OPENAIRE EMPTY QUERY"
        )

        return []

    search_query = " ".join(
        phrases
    ).strip()

    if not search_query:

        print(
            "OPENAIRE EMPTY SEARCH QUERY"
        )

        return []

    # =====================================================
    # VALIDATE MAX RESULTS
    # =====================================================

    try:

        max_results = int(
            max_results
        )

    except (
        TypeError,
        ValueError
    ):

        max_results = FINAL_RESULTS

    if max_results <= 0:

        max_results = FINAL_RESULTS

    final_limit = min(
        max_results,
        FINAL_RESULTS
    )

    # =====================================================
    # OPENAIRE REQUEST PARAMETERS
    # =====================================================

    params = {

        "search":
            search_query,

        "page":
            1,

        "pageSize":
            RAW_RESULTS
    }

    headers = {

        "Accept":
            "application/json",

        "User-Agent":
            "InnovaAI/1.0"
    }

    # =====================================================
    # API REQUEST
    # =====================================================

    try:

        with httpx.Client(
            headers=headers,
            timeout=httpx.Timeout(
                30.0,
                connect=10.0
            )
        ) as client:

            response = client.get(
                OPENAIRE_API_URL,
                params=params
            )

        print(
            "OPENAIRE STATUS:",
            response.status_code
        )

        print(
            "OPENAIRE QUERY:",
            search_query
        )

        if response.status_code == 429:

            print(
                "OPENAIRE RATE LIMIT"
            )

            return []

        if response.status_code == 403:

            print(
                "OPENAIRE FORBIDDEN"
            )

            return []

        response.raise_for_status()

    except httpx.TimeoutException:

        print(
            "OPENAIRE TIMEOUT"
        )

        return []

    except httpx.HTTPError as e:

        print(
            "OPENAIRE HTTP ERROR:",
            e
        )

        return []

    except Exception as e:

        print(
            "OPENAIRE UNKNOWN ERROR:",
            e
        )

        return []

    # =====================================================
    # PARSE JSON
    # =====================================================

    try:

        data = response.json()

    except ValueError:

        print(
            "OPENAIRE INVALID JSON"
        )

        return []

    # =====================================================
    # EXTRACT RAW ITEMS
    # =====================================================

    items = extract_results(
        data
    )

    print(
        "OPENAIRE RAW RESULT COUNT:",
        len(items)
    )

    if not items:

        print(
            "OPENAIRE RETURNED NO RESULTS"
        )

        return []

    # =====================================================
    # DETERMINISTIC RELEVANCE
    # =====================================================

    results = []

    seen_ids = set()

    for item in items:

        if not isinstance(item, dict):

            continue

        # =================================================
        # UNIQUE IDENTIFIER
        # =================================================

        openaire_id = (
            item.get("id")
            or ""
        )

        doi = extract_doi(
            item
        )

        unique_id = (
            doi
            or openaire_id
        )

        if unique_id:

            unique_id = str(
                unique_id
            ).strip().lower()

            if unique_id in seen_ids:

                continue

            seen_ids.add(
                unique_id
            )

        # =================================================
        # TITLE
        # =================================================

        title = extract_title(
            item
        )

        if not title:

            continue

        # =================================================
        # DESCRIPTION
        # =================================================

        description = extract_description(
            item
        )

        # =================================================
        # DETERMINISTIC RELEVANCE
        # =================================================

        try:

            relevance_score = (
                calculate_relevance(
                    phrases,
                    title,
                    description
                )
            )

        except Exception as e:

            print(
                "OPENAIRE RANKING ERROR:",
                title,
                e
            )

            relevance_score = 0

        relevance_score = float(
            relevance_score
        )

        print(
            "OPENAIRE CANDIDATE:",
            title,
            "score=",
            relevance_score
        )

        # =================================================
        # SAME EARLY SEMANTIC FILTER AS OTHER APIS
        # =================================================

        if (
            relevance_score < SEMANTIC_MIN_SCORE
            and not skip_semantic_filter
        ):

            print(
                "OPENAIRE FILTERED:",
                title,
                "score=",
                relevance_score
            )

            continue

        # =================================================
        # STORE RESULT
        # =================================================

        results.append({

            "source":
                "openaire",

            "title":
                title,

            "description":
                description,

            "authors":
                extract_authors(
                    item
                ),

            "published":
                extract_published(
                    item
                ),

            "url":
                extract_url(
                    item
                ),

            "doi":
                doi,

            "type":
                extract_type(
                    item
                ),

            "openaire_id":
                openaire_id,

            "relevance_score":
                relevance_score
        })

    # =====================================================
    # DETERMINISTIC SORT
    # =====================================================

    results.sort(
        key=lambda item:
            float(
                item.get(
                    "relevance_score",
                    0
                )
            ),
        reverse=True
    )

    print(
        "OPENAIRE SEMANTIC RESULTS:",
        len(results)
    )

    if not results:

        return []
    # =====================================================
    # MASTER SEARCH: SKIP SOURCE-LEVEL OLLAMA
    # =====================================================

    if skip_semantic_filter:

        print(
            "OPENAIRE SOURCE OLLAMA SKIPPED"
        )

        return results[:max_results]
    # =====================================================
    # TOP 15 FOR OLLAMA
    # =====================================================

    ollama_results = results[
        :OLLAMA_RESULTS
    ]

    print(
        "OPENAIRE RESULTS SELECTED "
        "FOR GLOBAL RERANKER:",
        len(ollama_results)
    )

    # =====================================================
    # GLOBAL OLLAMA RERANKING
    # =====================================================

    print(
        "\nOPENAIRE STARTING "
        "GLOBAL OLLAMA RERANKING"
    )

    try:

        reranked_results = global_ollama_rerank(
            ollama_results,
            top_k=len(ollama_results)
        )

    except Exception as e:

        print(
            "OPENAIRE GLOBAL "
            "RERANKER ERROR:",
            e
        )

        reranked_results = []

    # =====================================================
    # NORMALIZE RERANKER RESPONSE
    # =====================================================

    if not isinstance(
        reranked_results,
        list
    ):

        reranked_results = []

    # =====================================================
    # CHECK WHETHER OLLAMA ACTUALLY WORKED
    # =====================================================

    ollama_available = (

        bool(
            reranked_results
        )

        and any(

            float(

                result.get(
                    "global_semantic_score",
                    0
                )

                or 0

            ) > 0

            for result in reranked_results

            if isinstance(
                result,
                dict
            )
        )
    )

    print(
        "OPENAIRE OLLAMA AVAILABLE:",
        ollama_available
    )

    # =====================================================
    # FALLBACK
    # =====================================================

    if not ollama_available:

        print(
            "OPENAIRE GLOBAL RERANKER "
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
    # COMBINE SCORES
    # =====================================================

    else:

        print(
            "OPENAIRE USING "
            "OLLAMA SEMANTIC SCORES"
        )

        results = reranked_results

        for result in results:

            if not isinstance(
                result,
                dict
            ):

                continue

            deterministic_score = float(
                result.get(
                    "relevance_score",
                    0
                )
            )

            global_semantic_score = float(
                result.get(
                    "global_semantic_score",
                    deterministic_score
                )
            )

            print(
                "GLOBAL SCORE CHECK:",
                global_semantic_score
            )

            final_score = (
                deterministic_score
                * DETERMINISTIC_WEIGHT
                +
                global_semantic_score
                * GLOBAL_WEIGHT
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

            print(
                "SCORE DEBUG:",
                "deterministic=",
                deterministic_score,
                "global=",
                global_semantic_score,
                "final=",
                result[
                    "relevance_score"
                ]
            )

    # =====================================================
    # FINAL SORT
    # =====================================================

    results.sort(
        key=lambda item:
            float(
                item.get(
                    "relevance_score",
                    0
                )
            ),
        reverse=True
    )

    # =====================================================
    # FINAL RESULTS
    # =====================================================

    final_results = results[
        :final_limit
    ]

    print(
        "\nOPENAIRE FINAL RESULTS:",
        len(final_results)
    )

    return final_results


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":

    test_query = (
        "crop disease detection "
        "using deep learning"
    )

    results = search_openaire(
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
            "URL:",
            result.get(
                "url",
                ""
            )
        )

        print(
            "DOI:",
            result.get(
                "doi",
                ""
            )
        )

        print(
            "OpenAIRE ID:",
            result.get(
                "openaire_id",
                ""
            )
        )
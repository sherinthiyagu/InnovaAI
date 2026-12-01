# =========================================================
# OPENALEX SEARCH MODULE - KAGGLE READY
# =========================================================

import httpx

from services.relevance_scorer import calculate_relevance
from services.global_reranker import global_ollama_rerank


# =========================================================
# CONFIG
# =========================================================

OPENALEX_API_URL = "https://api.openalex.org/works"

RAW_RESULTS = 50
OLLAMA_RESULTS = 15
FINAL_RESULTS = 10

SEMANTIC_MIN_SCORE = 40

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
# RECONSTRUCT OPENALEX ABSTRACT
# =========================================================

def reconstruct_abstract(
    abstract_inverted_index
):
    """
    OpenAlex often stores abstracts as an inverted index.

    Example:

    {
        "crop": [0, 5],
        "disease": [1],
        "detection": [2]
    }

    This function reconstructs:

    crop disease detection ...
    """

    if not isinstance(
        abstract_inverted_index,
        dict
    ):
        return ""

    positions = {}

    for word, indexes in (
        abstract_inverted_index.items()
    ):

        if not isinstance(
            word,
            str
        ):
            continue

        if not isinstance(
            indexes,
            list
        ):
            continue

        for index in indexes:

            if not isinstance(
                index,
                int
            ):
                continue

            positions[index] = word

    if not positions:
        return ""

    max_position = max(
        positions.keys()
    )

    words = []

    for index in range(
        max_position + 1
    ):

        word = positions.get(
            index,
            ""
        )

        if word:
            words.append(word)

    return " ".join(words).strip()


# =========================================================
# EXTRACT TITLE
# =========================================================

def extract_title(item):

    if not isinstance(item, dict):
        return ""

    title = (
        item.get("title")
        or ""
    )

    if not isinstance(
        title,
        str
    ):
        return ""

    return title.strip()


# =========================================================
# EXTRACT DESCRIPTION / ABSTRACT
# =========================================================

def extract_description(item):

    if not isinstance(item, dict):
        return ""

    # -----------------------------------------------------
    # OpenAlex reconstructed abstract
    # -----------------------------------------------------

    abstract_index = item.get(
        "abstract_inverted_index"
    )

    abstract = reconstruct_abstract(
        abstract_index
    )

    if abstract:
        return abstract

    # -----------------------------------------------------
    # Fallback fields
    # -----------------------------------------------------

    for key in (
        "abstract",
        "description",
        "summary"
    ):

        value = item.get(
            key,
            ""
        )

        if isinstance(
            value,
            str
        ):

            value = value.strip()

            if value:
                return value

    return ""


# =========================================================
# EXTRACT AUTHORS
# =========================================================

def extract_authors(item):

    if not isinstance(
        item,
        dict
    ):
        return []

    authorships = (
        item.get("authorships")
        or []
    )

    if not isinstance(
        authorships,
        list
    ):
        return []

    authors = []

    for authorship in authorships:

        if not isinstance(
            authorship,
            dict
        ):
            continue

        author = (
            authorship.get("author")
            or {}
        )

        if not isinstance(
            author,
            dict
        ):
            continue

        name = (
            author.get("display_name")
            or ""
        ).strip()

        author_id = (
            author.get("id")
            or ""
        ).strip()

        if name:

            authors.append({

                "name":
                    name,

                "id":
                    author_id
            })

    return authors


# =========================================================
# EXTRACT DOI
# =========================================================

def extract_doi(item):

    if not isinstance(
        item,
        dict
    ):
        return None

    doi = (
        item.get("doi")
        or ""
    )

    if not isinstance(
        doi,
        str
    ):
        return None

    doi = doi.strip()

    if not doi:
        return None

    # Remove DOI URL prefix if present

    doi_prefixes = (

        "https://doi.org/",

        "http://doi.org/",

        "https://dx.doi.org/",

        "http://dx.doi.org/"
    )

    for prefix in doi_prefixes:

        if doi.lower().startswith(
            prefix
        ):

            doi = doi[
                len(prefix):
            ]

            break

    return doi.strip()


# =========================================================
# EXTRACT URL
# =========================================================

def extract_url(item):

    if not isinstance(
        item,
        dict
    ):
        return ""

    # -----------------------------------------------------
    # PRIMARY LOCATION
    # -----------------------------------------------------

    primary_location = (
        item.get("primary_location")
        or {}
    )

    if isinstance(
        primary_location,
        dict
    ):

        landing_page_url = (
            primary_location.get(
                "landing_page_url"
            )
            or ""
        )

        if isinstance(
            landing_page_url,
            str
        ):

            landing_page_url = (
                landing_page_url.strip()
            )

            if landing_page_url:
                return landing_page_url

        pdf_url = (
            primary_location.get(
                "pdf_url"
            )
            or ""
        )

        if isinstance(
            pdf_url,
            str
        ):

            pdf_url = pdf_url.strip()

            if pdf_url:
                return pdf_url

    # -----------------------------------------------------
    # OPEN ACCESS LOCATION
    # -----------------------------------------------------

    open_access = (
        item.get("open_access")
        or {}
    )

    if isinstance(
        open_access,
        dict
    ):

        oa_url = (
            open_access.get("oa_url")
            or ""
        )

        if isinstance(
            oa_url,
            str
        ):

            oa_url = oa_url.strip()

            if oa_url:
                return oa_url

    # -----------------------------------------------------
    # DOI FALLBACK
    # -----------------------------------------------------

    doi = extract_doi(item)

    if doi:

        return (
            f"https://doi.org/{doi}"
        )

    # -----------------------------------------------------
    # OPENALEX WORK URL
    # -----------------------------------------------------

    openalex_id = (
        item.get("id")
        or ""
    )

    if isinstance(
        openalex_id,
        str
    ):

        openalex_id = (
            openalex_id.strip()
        )

        if openalex_id:
            return openalex_id

    return ""


# =========================================================
# EXTRACT PUBLICATION DATE
# =========================================================

def extract_published(item):

    if not isinstance(
        item,
        dict
    ):
        return None

    for key in (

        "publication_date",

        "from_publication_date",

        "created_date"

    ):

        value = item.get(key)

        if value:

            return value

    return None


# =========================================================
# EXTRACT SOURCE / JOURNAL
# =========================================================

def extract_container_title(item):

    if not isinstance(
        item,
        dict
    ):
        return ""

    primary_location = (
        item.get("primary_location")
        or {}
    )

    if not isinstance(
        primary_location,
        dict
    ):
        return ""

    source = (
        primary_location.get("source")
        or {}
    )

    if not isinstance(
        source,
        dict
    ):
        return ""

    source_name = (
        source.get("display_name")
        or ""
    )

    if not isinstance(
        source_name,
        str
    ):
        return ""

    return source_name.strip()


# =========================================================
# EXTRACT CONCEPTS
# =========================================================

def extract_concepts(item):

    if not isinstance(
        item,
        dict
    ):
        return []

    concepts = (
        item.get("concepts")
        or []
    )

    if not isinstance(
        concepts,
        list
    ):
        return []

    extracted = []

    for concept in concepts:

        if not isinstance(
            concept,
            dict
        ):
            continue

        name = (
            concept.get(
                "display_name"
            )
            or ""
        ).strip()

        score = concept.get(
            "score",
            0
        )

        if name:

            extracted.append({

                "name":
                    name,

                "score":
                    score
            })

    return extracted


# =========================================================
# EXTRACT TYPE
# =========================================================

def extract_type(item):

    if not isinstance(
        item,
        dict
    ):
        return "publication"

    work_type = (
        item.get("type")
        or "publication"
    )

    if not isinstance(
        work_type,
        str
    ):
        return "publication"

    return work_type.strip()


# =========================================================
# SEARCH OPENALEX
# =========================================================

def search_openalex(
    query,
    max_results=FINAL_RESULTS,
    skip_semantic_filter=False
):

    # =====================================================
    # NORMALIZE QUERY
    # =====================================================

    phrases = normalize_query(
        query
    )

    if not phrases:

        print(
            "OPENALEX EMPTY QUERY"
        )

        return []

    search_query = " ".join(
        phrases
    ).strip()

    if not search_query:

        print(
            "OPENALEX EMPTY SEARCH QUERY"
        )

        return []

    # =====================================================
    # VALIDATE FINAL LIMIT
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
    # OPENALEX PARAMETERS
    # =====================================================

    params = {

        "search":
            search_query,

        "per-page":
            RAW_RESULTS,

        "page":
            1,

        "select":
            ",".join([

                "id",

                "doi",

                "title",

                "abstract_inverted_index",

                "authorships",

                "publication_date",

                "type",

                "primary_location",

                "open_access",

                "concepts",

                "cited_by_count"

            ])
    }

    headers = {

        "Accept":
            "application/json",

        "User-Agent":
            "InnovaAI/1.0"
    }

    # =====================================================
    # OPENALEX API REQUEST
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

                OPENALEX_API_URL,

                params=params
            )

        print(
            "OPENALEX STATUS:",
            response.status_code
        )

        print(
            "OPENALEX QUERY:",
            search_query
        )

        # -------------------------------------------------
        # RATE LIMIT
        # -------------------------------------------------

        if response.status_code == 429:

            print(
                "OPENALEX RATE LIMIT"
            )

            return []

        # -------------------------------------------------
        # FORBIDDEN
        # -------------------------------------------------

        if response.status_code == 403:

            print(
                "OPENALEX FORBIDDEN"
            )

            return []

        response.raise_for_status()

    except httpx.TimeoutException:

        print(
            "OPENALEX TIMEOUT"
        )

        return []

    except httpx.HTTPError as e:

        print(
            "OPENALEX HTTP ERROR:",
            e
        )

        return []

    except Exception as e:

        print(
            "OPENALEX UNKNOWN ERROR:",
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
            "OPENALEX INVALID JSON"
        )

        return []

    # =====================================================
    # EXTRACT RAW RESULTS
    # =====================================================

    items = (
        data.get("results", [])
        if isinstance(data, dict)
        else []
    )

    if not isinstance(
        items,
        list
    ):

        print(
            "OPENALEX INVALID RESULTS FORMAT"
        )

        return []

    print(
        "OPENALEX RAW RESULT COUNT:",
        len(items)
    )

    if not items:

        print(
            "OPENALEX RETURNED NO RESULTS"
        )

        return []

    # =====================================================
    # DETERMINISTIC RELEVANCE
    # =====================================================

    results = []

    seen_ids = set()

    for item in items:

        if not isinstance(
            item,
            dict
        ):
            continue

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

        description = (
            extract_description(
                item
            )
        )

        # =================================================
        # DOI / UNIQUE ID
        # =================================================

        doi = extract_doi(
            item
        )

        openalex_id = (
            item.get("id")
            or ""
        )

        unique_id = (
            doi
            or openalex_id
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
        # DETERMINISTIC SCORE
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
                "OPENALEX RANKING ERROR:",
                title,
                e
            )

            relevance_score = 0

        print(
            "OPENALEX CANDIDATE:",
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
                "OPENALEX FILTERED:",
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
                "openalex",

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

            "openalex_id":
                openalex_id,

            "container_title":
                extract_container_title(
                    item
                ),

            "concepts":
                extract_concepts(
                    item
                ),

            "cited_by_count":
                item.get(
                    "cited_by_count",
                    0
                ),

            "relevance_score":
                float(
                    relevance_score
                )
        })

    # =====================================================
    # SORT DETERMINISTIC RESULTS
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
        "OPENALEX SEMANTIC RESULTS:",
        len(results)
    )

    if not results:

        return []
    # =====================================================
    # MASTER SEARCH: SKIP SOURCE-LEVEL OLLAMA
    # =====================================================

    if skip_semantic_filter:

        print(
            "OPENALEX SOURCE OLLAMA SKIPPED"
        )

        return results[:final_limit]
    # =====================================================
    # SELECT TOP 15 FOR OLLAMA
    # =====================================================

    ollama_results = results[
        :OLLAMA_RESULTS
    ]

    print(
        "\nOPENALEX RESULTS SELECTED "
        "FOR GLOBAL RERANKER:",
        len(ollama_results)
    )

    # =====================================================
    # GLOBAL OLLAMA RERANKING
    # =====================================================

    print(
        "\nOPENALEX STARTING "
        "GLOBAL OLLAMA RERANKING"
    )

    try:

               reranked_results = global_ollama_rerank(
            ollama_results,
            top_k=len(ollama_results)
        )
    except Exception as e:

        print(
            "OPENALEX GLOBAL "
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

            isinstance(
                result,
                dict
            )

            and float(

                result.get(
                    "global_semantic_score",
                    0
                )

                or 0

            ) > 0

            for result in reranked_results
        )
    )

    print(
        "OPENALEX OLLAMA AVAILABLE:",
        ollama_available
    )

    # =====================================================
    # FALLBACK
    # =====================================================

    if not ollama_available:

        print(
            "OPENALEX GLOBAL RERANKER "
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
            "OPENALEX USING "
            "OLLAMA SEMANTIC SCORES"
        )

        results = []

        for result in reranked_results:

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
                    0
                )
            )

            print(
                "GLOBAL SCORE CHECK:",
                global_semantic_score
            )

            # ---------------------------------------------
            # FINAL SCORE
            # ---------------------------------------------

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

            results.append(
                result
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
        "\nOPENALEX FINAL RESULTS:",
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

    results = search_openalex(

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
            "Published:",
            result.get(
                "published",
                ""
            )
        )

        print(
            "Citations:",
            result.get(
                "cited_by_count",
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
            "OpenAlex ID:",
            result.get(
                "openalex_id",
                ""
            )
        )
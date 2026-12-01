import httpx

from services.relevance_scorer import calculate_relevance
from services.global_reranker import global_ollama_rerank


# =========================================================
# SEMANTIC SCHOLAR API
# =========================================================

SEMANTIC_SCHOLAR_API_URL = (
    "https://api.semanticscholar.org/"
    "graph/v1/paper/search"
)


# =========================================================
# CONFIG
# =========================================================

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
# EXTRACT DOI
# =========================================================

def extract_doi(external_ids):

    if not isinstance(
        external_ids,
        dict
    ):
        return None

    doi = external_ids.get(
        "DOI"
    )

    if not doi:
        return None

    doi = str(
        doi
    ).strip()

    if not doi:
        return None

    # Return normalized DOI URL
    if doi.startswith(
        "http://"
    ) or doi.startswith(
        "https://"
    ):

        return doi

    return (
        f"https://doi.org/{doi}"
    )


# =========================================================
# EXTRACT AUTHORS
# =========================================================

def extract_authors(authors):

    if not isinstance(
        authors,
        list
    ):
        return []

    extracted_authors = []

    for author in authors:

        if isinstance(
            author,
            str
        ):

            author = author.strip()

            if author:

                extracted_authors.append(
                    {
                        "name": author
                    }
                )

            continue

        if not isinstance(
            author,
            dict
        ):
            continue

        name = (
            author.get(
                "name"
            )
            or ""
        ).strip()

        if name:

            extracted_authors.append(
                {
                    "name": name
                }
            )

    return extracted_authors


# =========================================================
# SEARCH SEMANTIC SCHOLAR
# =========================================================

def search_semantic_scholar(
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
            "SEMANTIC SCHOLAR EMPTY QUERY"
        )

        return []

    search_query = " ".join(
        phrases
    ).strip()

    if not search_query:

        print(
            "SEMANTIC SCHOLAR EMPTY SEARCH QUERY"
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
    # REQUEST PARAMETERS
    # =====================================================

    params = {

        "query":
            search_query,

        "limit":
            RAW_RESULTS,

        "offset":
            0,

        "fields":
            (
                "paperId,"
                "title,"
                "abstract,"
                "authors,"
                "year,"
                "publicationDate,"
                "venue,"
                "url,"
                "externalIds,"
                "citationCount,"
                "referenceCount,"
                "influentialCitationCount,"
                "publicationTypes,"
                "openAccessPdf"
            )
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
                SEMANTIC_SCHOLAR_API_URL,
                params=params
            )

        print(
            "SEMANTIC SCHOLAR STATUS:",
            response.status_code
        )

        print(
            "SEMANTIC SCHOLAR QUERY:",
            search_query
        )

        print(
            "SEMANTIC SCHOLAR REQUESTED RESULTS:",
            RAW_RESULTS
        )

        if response.status_code == 429:

            print(
                "SEMANTIC SCHOLAR RATE LIMIT"
            )

            return []

        if response.status_code == 403:

            print(
                "SEMANTIC SCHOLAR FORBIDDEN"
            )

            return []

        response.raise_for_status()

    except httpx.TimeoutException:

        print(
            "SEMANTIC SCHOLAR TIMEOUT"
        )

        return []

    except httpx.HTTPError as e:

        print(
            "SEMANTIC SCHOLAR HTTP ERROR:",
            e
        )

        return []

    except Exception as e:

        print(
            "SEMANTIC SCHOLAR UNKNOWN ERROR:",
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
            "SEMANTIC SCHOLAR INVALID JSON"
        )

        return []

    # =====================================================
    # RAW ITEMS
    # =====================================================

    items = (
        data.get(
            "data",
            []
        )
        if isinstance(
            data,
            dict
        )
        else []
    )

    if not isinstance(
        items,
        list
    ):

        print(
            "SEMANTIC SCHOLAR INVALID DATA FORMAT"
        )

        return []

    print(
        "SEMANTIC SCHOLAR RAW RESULT COUNT:",
        len(items)
    )

    if not items:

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
        # UNIQUE PAPER ID
        # =================================================

        paper_id = (
            item.get(
                "paperId"
            )
            or ""
        ).strip()

        if paper_id:

            if paper_id in seen_ids:
                continue

            seen_ids.add(
                paper_id
            )

        # =================================================
        # TITLE
        # =================================================

        title = (
            item.get(
                "title"
            )
            or ""
        ).strip()

        if not title:
            continue

        # =================================================
        # ABSTRACT
        # =================================================

        abstract = (
            item.get(
                "abstract"
            )
            or ""
        ).strip()

        # =================================================
        # DETERMINISTIC RELEVANCE
        # =================================================

        try:

            relevance_score = (
                calculate_relevance(
                    phrases,
                    title,
                    abstract
                )
            )

        except Exception as e:

            print(
                "SEMANTIC SCHOLAR RANKING ERROR:",
                title,
                e
            )

            relevance_score = 0

        print(
            "SEMANTIC SCHOLAR CANDIDATE:",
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
                "SEMANTIC SCHOLAR FILTERED:",
                title,
                "score=",
                relevance_score
            )

            continue

        # =================================================
        # DOI
        # =================================================

        external_ids = (
            item.get(
                "externalIds"
            )
            or {}
        )

        doi = extract_doi(
            external_ids
        )

        # =================================================
        # PAPER URL
        # =================================================

        paper_url = (
            item.get(
                "url"
            )
            or ""
        ).strip()

        # Prefer DOI when available
        final_url = (
            doi
            or paper_url
        )

        # =================================================
        # AUTHORS
        # =================================================

        authors = extract_authors(
            item.get(
                "authors",
                []
            )
        )

        # =================================================
        # OPEN ACCESS PDF
        # =================================================

        open_access_pdf = (
            item.get(
                "openAccessPdf"
            )
            or {}
        )

        pdf_url = None

        if isinstance(
            open_access_pdf,
            dict
        ):

            pdf_url = (
                open_access_pdf.get(
                    "url"
                )
            )

        # =================================================
        # STORE RESULT
        # =================================================

        results.append({

            "source":
                "semantic_scholar",

            "title":
                title,

            "description":
                abstract,

            "abstract":
                abstract,

            "authors":
                authors,

            "published":
                (
                    item.get(
                        "publicationDate"
                    )
                    or item.get(
                        "year"
                    )
                ),

            "year":
                item.get(
                    "year"
                ),

            "venue":
                item.get(
                    "venue"
                ),

            "url":
                final_url,

            "semantic_scholar_url":
                paper_url,

            "doi":
                doi,

            "semantic_scholar_id":
                paper_id,

            "citation_count":
                item.get(
                    "citationCount",
                    0
                ),

            "reference_count":
                item.get(
                    "referenceCount",
                    0
                ),

            "influential_citation_count":
                item.get(
                    "influentialCitationCount",
                    0
                ),

            "publication_types":
                item.get(
                    "publicationTypes",
                    []
                ),

            "pdf_url":
                pdf_url,

            "relevance_score":
                float(
                    relevance_score
                )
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
        "SEMANTIC SCHOLAR "
        "DETERMINISTIC RESULTS:",
        len(results)
    )

    if not results:
        return []

    # =====================================================
    # TOP 15 FOR OLLAMA
    # =====================================================

    ollama_results = results[
        :OLLAMA_RESULTS
    ]

    print(
        "SEMANTIC SCHOLAR RESULTS "
        "SELECTED FOR GLOBAL RERANKER:",
        len(ollama_results)
    )

    # =====================================================
    # GLOBAL OLLAMA RERANKING
    # =====================================================

    print(
        "\nSEMANTIC SCHOLAR STARTING "
        "GLOBAL OLLAMA RERANKING"
    )

    try:

                reranked_results = global_ollama_rerank(
            ollama_results,
            top_k=len(ollama_results)
        )

    except Exception as e:

        print(
            "SEMANTIC SCHOLAR GLOBAL "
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
        "SEMANTIC SCHOLAR OLLAMA AVAILABLE:",
        ollama_available
    )

    # =====================================================
    # FALLBACK
    # =====================================================

    if not ollama_available:

        print(
            "SEMANTIC SCHOLAR GLOBAL RERANKER "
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
    # COMBINE DETERMINISTIC + GLOBAL SCORES
    # =====================================================

    else:

        print(
            "SEMANTIC SCHOLAR USING "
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

            results.append(
                result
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
        "\nSEMANTIC SCHOLAR FINAL RESULTS:",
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

    results = search_semantic_scholar(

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
            "Semantic Scholar ID:",
            result.get(
                "semantic_scholar_id",
                ""
            )
        )
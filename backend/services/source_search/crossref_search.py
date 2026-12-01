import httpx

from services.relevance_scorer import calculate_relevance


# =========================================================
# CONFIG
# =========================================================

CROSSREF_API_URL = "https://api.crossref.org/works"

RAW_RESULTS = 50
FINAL_RESULTS = 10

SEMANTIC_MIN_SCORE = 40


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
# SEARCH CROSSREF
# =========================================================

def search_crossref(

    query,

    max_results=FINAL_RESULTS,
    skip_semantic_filter=False

):

    # =====================================================
    # NORMALIZE QUERY
    # =====================================================

    phrases = normalize_query(query)

    if not phrases:

        print("CROSSREF EMPTY QUERY")

        return []

    # =====================================================
    # BUILD SEARCH QUERY
    # =====================================================

    search_query = " ".join(phrases)

    print("\nCROSSREF QUERY:", search_query)

    # =====================================================
    # CROSSREF RAW SEARCH
    # =====================================================

    params = {

        "query": search_query,

        "rows": RAW_RESULTS,

        "select": (
            "DOI,title,author,abstract,"
            "published,URL,type,"
            "container-title,publisher"
        )
    }

    headers = {

        "User-Agent": "InnovaAI/1.0"
    }

    try:

        response = httpx.get(

            CROSSREF_API_URL,

            params=params,

            headers=headers,

            timeout=15

        )

        print(
            "CROSSREF STATUS:",
            response.status_code
        )

        if response.status_code == 429:

            print("CROSSREF RATE LIMIT")

            return []

        response.raise_for_status()

    except httpx.TimeoutException:

        print("CROSSREF TIMEOUT")

        return []

    except httpx.HTTPError as e:

        print("CROSSREF ERROR:", e)

        return []

    # =====================================================
    # PARSE JSON
    # =====================================================

    try:

        data = response.json()

    except ValueError:

        print("CROSSREF INVALID JSON RESPONSE")

        return []

    # =====================================================
    # RAW ITEMS
    # =====================================================

    items = (

        data

        .get("message", {})

        .get("items", [])

    )

    print(
        "CROSSREF RAW RESULT COUNT:",
        len(items)
    )

    if not items:

        return []

    # =====================================================
    # DETERMINISTIC RELEVANCE
    # =====================================================

    results = []

    for item in items:

        # =================================================
        # TITLE
        # =================================================

        titles = item.get("title") or []

        title = (

            titles[0]

            if titles

            else ""

        ).strip()

        if not title:

            continue

        # =================================================
        # ABSTRACT
        # =================================================

        abstract = (

            item.get("abstract") or ""

        ).strip()

        # =================================================
        # DETERMINISTIC SCORE
        # =================================================

        try:

            relevance_score = calculate_relevance(

                phrases,

                title,

                abstract

            )

        except Exception as e:

            print(
                "CROSSREF RANKING ERROR:",
                e
            )

            relevance_score = 0

        # =================================================
        # MINIMUM FILTER
        # =================================================

        if (
            relevance_score < SEMANTIC_MIN_SCORE
            and not skip_semantic_filter
        ):

            continue

        # =================================================
        # BUILD RESULT
        # =================================================

        result = {

            "source": "crossref",

            "title": title,

            "description": abstract,

            "authors": item.get("author", []),

            "published": item.get("published"),

            "url": item.get("URL", ""),

            "doi": item.get("DOI", ""),

            "type": item.get("type", ""),

            "container_title": item.get(
                "container-title",
                []
            ),

            "publisher": item.get("publisher", ""),

            "relevance_score": float(relevance_score),

            "semantic_score": 0.0,

            "semantic_reason": "Awaiting master global reranking"

        }

        results.append(result)

        print(
            "CROSSREF CANDIDATE:",
            title,
            "score=",
            relevance_score
        )

    # =====================================================
    # DETERMINISTIC SORT
    # =====================================================

    results.sort(

        key=lambda item: float(
            item.get("relevance_score", 0)
        ),

        reverse=True

    )

    print(
        "CROSSREF SEMANTIC RESULTS:",
        len(results)
    )

    if not results:

        return []

    # =====================================================
    # FINAL TOP RESULTS
    # =====================================================

    final_results = results[:max_results]

    print(
        "\nCROSSREF FINAL RESULTS:",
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

    results = search_crossref(

        test_query,

        max_results=FINAL_RESULTS

    )

    print(
        "\nRESULTS:",
        len(results)
    )

    for index, result in enumerate(results, 1):

        print(
            f"\n{index}. {result.get('title', '')}"
        )

        print(
            "Relevance:",
            result.get("relevance_score", 0)
        )

        print(
            "Semantic Score:",
            result.get("semantic_score", 0)
        )

        print(
            "URL:",
            result.get("url", "")
        )

        print(
            "DOI:",
            result.get("doi", "")
        )
import httpx
from urllib.parse import quote

from services.relevance_scorer import calculate_relevance
from services.global_reranker import global_ollama_rerank


# =========================================================
# CONFIG
# =========================================================

DOAJ_API_URL = "https://doaj.org/api/search/articles"

RAW_RESULTS = 50
OLLAMA_RESULTS = 15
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
# SEARCH DOAJ
# =========================================================

def search_doaj(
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
            "DOAJ EMPTY QUERY"
        )

        return []


    # =====================================================
    # ORIGINAL QUERY
    # =====================================================

    original_query = " ".join(
        phrases
    )


    if not original_query:

        print(
            "DOAJ EMPTY SEARCH QUERY"
        )

        return []


    print(
        "\nDOAJ ORIGINAL QUERY:",
        original_query
    )


    # =====================================================
    # DOAJ API REQUEST
    # =====================================================

    try:

        encoded_query = quote(
            original_query,
            safe=""
        )


        response = httpx.get(

            f"{DOAJ_API_URL}/{encoded_query}",

            params={

                "page": 1,

                "pageSize": RAW_RESULTS
            },

            timeout=15
        )


        print(
            "DOAJ STATUS:",
            response.status_code
        )


        print(
            "DOAJ QUERY:",
            original_query
        )


        if response.status_code == 429:

            print(
                "DOAJ RATE LIMIT"
            )

            return []


        response.raise_for_status()


    except httpx.TimeoutException:

        print(
            "DOAJ TIMEOUT"
        )

        return []


    except httpx.HTTPError as e:

        print(
            "DOAJ ERROR:",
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
            "DOAJ INVALID JSON RESPONSE"
        )

        return []


    # =====================================================
    # RAW RECORDS
    # =====================================================

    records = data.get(
        "results",
        []
    )


    print(
        "DOAJ RAW RESULT COUNT:",
        len(records)
    )


    if not records:

        return []


    # =====================================================
    # DETERMINISTIC RELEVANCE
    # =====================================================

    results = []


    for record in records:

        # =================================================
        # BIBJSON
        # =================================================

        bibjson = record.get(
            "bibjson",
            {}
        )


        if not isinstance(
            bibjson,
            dict
        ):

            continue


        # =================================================
        # TITLE
        # =================================================

        title = (

            bibjson.get(
                "title",
                ""
            )

            or ""

        ).strip()


        if not title:

            continue


        print(
            "PROCESSING ARTICLE:",
            title
        )


        # =================================================
        # ABSTRACT
        # =================================================

        abstract = (

            bibjson.get(
                "abstract",
                ""
            )

            or ""

        ).strip()


        # =================================================
        # AUTHORS
        # =================================================

        authors = bibjson.get(
            "author",
            []
        )


        if not isinstance(
            authors,
            list
        ):

            authors = []


        # =================================================
        # PUBLICATION YEAR
        # =================================================

        published = bibjson.get(
            "year",
            ""
        )


        # =================================================
        # URL
        # =================================================

        links = bibjson.get(
            "link",
            []
        )


        url = ""


        if isinstance(
            links,
            list
        ):

            for link in links:

                if not isinstance(
                    link,
                    dict
                ):

                    continue


                candidate_url = (

                    link.get(
                        "url",
                        ""
                    )

                    or ""

                ).strip()


                if candidate_url:

                    url = candidate_url

                    break


        # =================================================
        # DETERMINISTIC SCORE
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

                "DOAJ RANKING ERROR:",

                title,

                e

            )

            relevance_score = 0


        # =================================================
        # SEMANTIC FILTER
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

            "source":
                "doaj",


            "title":
                title,


            "description":
                abstract,


            "abstract":
                abstract,


            "authors":
                authors,


            "published":
                published,


            "url":
                url,


            "relevance_score":
                float(
                    relevance_score
                )

        }


        results.append(
            result
        )


        print(

            "DOAJ CANDIDATE:",

            title,

            "score=",

            relevance_score

        )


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

        "DOAJ SEMANTIC RESULTS:",

        len(results)

    )


    if not results:

        return []

    # =====================================================
    # MASTER SEARCH: SKIP SOURCE-LEVEL OLLAMA
    # =====================================================

    if skip_semantic_filter:

        print(
            "DOAJ SOURCE OLLAMA SKIPPED"
        )

        return results[:max_results]
    # =====================================================
    # TOP 15 FOR OLLAMA
    # =====================================================

    ollama_results = results[
        :OLLAMA_RESULTS
    ]


    print(

        "\nDOAJ RESULTS SELECTED "
        "FOR GLOBAL RERANKER:",

        len(ollama_results)

    )


    for i, item in enumerate(
        ollama_results
    ):

        print(

            "OLLAMA CANDIDATE:",

            i,

            item.get(
                "title",
                ""
            )

        )


    # =====================================================
    # GLOBAL OLLAMA RERANKING
    # =====================================================

    print(

        "\nDOAJ STARTING GLOBAL "
        "OLLAMA RERANKING"

    )


    try:

        reranked_results = global_ollama_rerank(

            query=original_query,

            results=ollama_results,

            top_k=OLLAMA_RESULTS

        )


    except Exception as e:

        print(

            "DOAJ GLOBAL RERANKER ERROR:",

            e

        )

        reranked_results = []


    # =====================================================
    # HANDLE NONE
    # =====================================================

    if reranked_results is None:

        reranked_results = []


    print(

        "DOAJ GLOBAL RERANKER COMPLETED:",

        len(reranked_results)

    )


    # =====================================================
    # RERANKER UNAVAILABLE
    # =====================================================

    if not reranked_results:

        print(

            "DOAJ GLOBAL RERANKER "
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
    # RERANKER AVAILABLE
    # =====================================================

    else:

        results = reranked_results


        for result in results:

            # =================================================
            # DETERMINISTIC SCORE
            # =================================================

            deterministic_score = float(

                result.get(

                    "relevance_score",

                    0

                )

            )


            # =================================================
            # GLOBAL SEMANTIC SCORE
            # =================================================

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


            # =================================================
            # 40% DETERMINISTIC
            # 60% OLLAMA
            # =================================================

            final_score = (

                deterministic_score * 0.40

                +

                global_semantic_score * 0.60

            )


            # =================================================
            # STORE SEMANTIC SCORE
            # =================================================

            result[
                "semantic_score"
            ] = round(

                global_semantic_score,

                2

            )


            # =================================================
            # STORE SEMANTIC REASON
            # =================================================

            result[
                "semantic_reason"
            ] = (

                result.get(

                    "global_semantic_reason",

                    ""

                )

                or ""

            )


            # =================================================
            # STORE FINAL SCORE
            # =================================================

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
    # FINAL TOP 10
    # =====================================================

    final_results = results[
        :max_results
    ]


    print(

        "\nDOAJ FINAL RESULTS:",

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


    results = search_doaj(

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
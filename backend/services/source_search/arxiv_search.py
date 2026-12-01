import time
import requests
import xml.etree.ElementTree as ET

from requests.exceptions import RequestException

from services.relevance_scorer import calculate_relevance
from services.global_reranker import global_ollama_rerank


# =========================================================
# CONFIG
# =========================================================

ARXIV_API_URL = (
    "https://export.arxiv.org/api/query"
)

RAW_RESULTS = 50

SEMANTIC_MIN_SCORE = 40

OLLAMA_RESULTS = 15

FINAL_RESULTS = 10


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
# BUILD ARXIV QUERY
# =========================================================

def build_arxiv_query(phrases):

    queries = []

    for phrase in phrases:

        phrase = phrase.strip()

        if not phrase:
            continue

        phrase = phrase.replace('"', "")

        queries.append(
            f'all:{phrase}'
        )

    return " OR ".join(queries)


# =========================================================
# SEARCH ARXIV
# =========================================================

def search_arxiv(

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
            "ARXIV EMPTY QUERY"
        )

        return []


    # =====================================================
    # ORIGINAL QUERY
    # =====================================================

    original_query = " ".join(
        phrases
    )


    print(

        "\nARXIV ORIGINAL QUERY:",

        original_query

    )


    # =====================================================
    # BUILD ARXIV SEARCH QUERY
    # =====================================================

    search_query = build_arxiv_query(
        phrases
    )


    if not search_query:

        print(
            "ARXIV EMPTY SEARCH QUERY"
        )

        return []


    # =====================================================
    # REQUEST PARAMETERS
    # =====================================================

    params = {

        "search_query":
            search_query,

        "start":
            0,

        "max_results":
            RAW_RESULTS,

        "sortBy":
            "relevance",

        "sortOrder":
            "descending"

    }


    print(

        "ARXIV QUERY:",

        search_query

    )


        # =====================================================
    # ARXIV REQUEST
    # =====================================================

    try:

        response = requests.get(

            ARXIV_API_URL,

            params=params,

            headers={

                "User-Agent":
                    "InnovaAI/1.0 (research project)"

            },

            timeout=1800

        )


        print(

            "ARXIV STATUS:",

            response.status_code

        )


        if response.status_code == 429:

            print(

                "ARXIV RATE LIMIT: 429"

            )


            retry_after = response.headers.get(

                "Retry-After"

            )


            if retry_after:

                try:

                    wait_seconds = int(

                        retry_after

                    )

                except ValueError:

                    wait_seconds = 180

            else:

                wait_seconds = 60


            print(

                "ARXIV RETRY AFTER:",

                wait_seconds,

                "seconds"

            )


            time.sleep(

                wait_seconds

            )


            response = requests.get(

                ARXIV_API_URL,

                params=params,

                headers={

                    "User-Agent":
                        "InnovaAI/1.0 (research project)"

                },

                timeout=1800

            )


            print(

                "ARXIV RETRY STATUS:",

                response.status_code

            )


        response.raise_for_status()


    except requests.exceptions.Timeout:

        print(

            "ARXIV TIMEOUT"

        )

        return []


    except requests.exceptions.HTTPError as e:

        print(

            "ARXIV HTTP ERROR:",

            e

        )

        return []


    except RequestException as e:

        print(

            "ARXIV REQUEST ERROR:",

            e

        )

        return []


    # =====================================================
    # XML PARSE
    # =====================================================

    try:

        root = ET.fromstring(
            response.text
        )


    except ET.ParseError as e:

        print(

            "ARXIV XML PARSE ERROR:",

            e

        )

        return []


    namespace = {

        "atom":
            "http://www.w3.org/2005/Atom",

        "arxiv":
            "http://arxiv.org/schemas/atom"

    }


    entries = root.findall(

        "atom:entry",

        namespace

    )


    print(

        "ARXIV ENTRY COUNT:",

        len(entries)

    )


    if not entries:

        return []


    # =====================================================
    # PARSE RESULTS
    # =====================================================

    results = []


    for entry in entries:


        # =================================================
        # TITLE
        # =================================================

        title = entry.findtext(

            "atom:title",

            default="",

            namespaces=namespace

        )


        title = " ".join(
            title.split()
        )


        if not title:
            continue


        # =================================================
        # SUMMARY
        # =================================================

        summary = entry.findtext(

            "atom:summary",

            default="",

            namespaces=namespace

        )


        summary = " ".join(
            summary.split()
        )


        # =================================================
        # PUBLISHED DATE
        # =================================================

        published = entry.findtext(

            "atom:published",

            default="",

            namespaces=namespace

        ).strip()


        # =================================================
        # UPDATED DATE
        # =================================================

        updated = entry.findtext(

            "atom:updated",

            default="",

            namespaces=namespace

        ).strip()


        # =================================================
        # AUTHORS
        # =================================================

        authors = []


        for author in entry.findall(

            "atom:author",

            namespace

        ):

            name = author.findtext(

                "atom:name",

                default="",

                namespaces=namespace

            )


            name = name.strip()


            if name:

                authors.append(
                    name
                )


        # =================================================
        # ARXIV ID
        # =================================================

        arxiv_id = entry.findtext(

            "atom:id",

            default="",

            namespaces=namespace

        ).strip()


        # =================================================
        # URL
        # =================================================

        url = ""


        for link in entry.findall(

            "atom:link",

            namespace

        ):

            rel = link.attrib.get(

                "rel",

                ""

            )


            href = link.attrib.get(

                "href",

                ""

            )


            if rel == "alternate":

                url = href

                break


        # Fallback URL

        if not url:

            url = arxiv_id


        # =================================================
        # CATEGORIES
        # =================================================

        categories = []


        for category in entry.findall(

            "atom:category",

            namespace

        ):

            term = category.attrib.get(

                "term",

                ""

            )


            if term:

                categories.append(
                    term
                )


        # =================================================
        # DETERMINISTIC RELEVANCE
        # =================================================

        try:

            relevance_score = (

                calculate_relevance(

                    phrases,

                    title,

                    summary

                )

            )


        except Exception as e:

            print(

                "ARXIV RANKING ERROR:",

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
                "arxiv",


            "title":
                title,


            "description":
                summary,


            "authors":
                authors,


            "published":
                published,


            "updated":
                updated,


            "url":
                url,


            "arxiv_id":
                arxiv_id,


            "categories":
                categories,


            "relevance_score":
                float(
                    relevance_score
                )

        }


        results.append(
            result
        )


        print(

            "ARXIV CANDIDATE:",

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

        "ARXIV SEMANTIC RESULTS:",

        len(results)

    )


    if not results:

        return []

    # =====================================================
    # MASTER SEARCH: SKIP SOURCE-LEVEL OLLAMA
    # =====================================================

    if skip_semantic_filter:

        print(
            "ARXIV SOURCE OLLAMA SKIPPED"
        )

        return results[:max_results]
    # =====================================================
    # TOP RESULTS FOR OLLAMA
    # =====================================================

    ollama_results = results[
        :OLLAMA_RESULTS
    ]


    print(

        "\nARXIV RESULTS SELECTED "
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

        "\nARXIV STARTING GLOBAL "
        "OLLAMA RERANKING"

    )


    try:

        reranked_results = global_ollama_rerank(
    ollama_results,
    top_k=OLLAMA_RESULTS
)


    except Exception as e:

        print(

            "ARXIV GLOBAL RERANKER ERROR:",

            e

        )

        reranked_results = []


    # =====================================================
    # SAFETY CHECK
    # =====================================================

    if reranked_results is None:

        reranked_results = []


    print(

        "ARXIV GLOBAL RERANKER COMPLETED:",

        len(reranked_results)

    )


    # =====================================================
    # RERANKER UNAVAILABLE
    # =====================================================

    if not reranked_results:

        print(

            "ARXIV GLOBAL RERANKER "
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

            # -------------------------------------------------
            # DETERMINISTIC SCORE
            # -------------------------------------------------

            deterministic_score = float(

                result.get(

                    "relevance_score",

                    0

                )

            )


            # -------------------------------------------------
            # GLOBAL SEMANTIC SCORE
            # -------------------------------------------------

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


            # -------------------------------------------------
            # 40% DETERMINISTIC
            # 60% GLOBAL OLLAMA
            # -------------------------------------------------

            final_score = (

                deterministic_score * 0.40

                +

                global_semantic_score * 0.60

            )


            # -------------------------------------------------
            # STORE SEMANTIC SCORE
            # -------------------------------------------------

            result[
                "semantic_score"
            ] = round(

                global_semantic_score,

                2

            )


            # -------------------------------------------------
            # STORE SEMANTIC REASON
            # -------------------------------------------------

            result[
                "semantic_reason"
            ] = (

                result.get(

                    "global_semantic_reason",

                    ""

                )

                or ""

            )


            # -------------------------------------------------
            # STORE FINAL SCORE
            # -------------------------------------------------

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
    # FINAL TOP RESULTS
    # =====================================================

    final_results = results[
        :max_results
    ]


    print(

        "\nARXIV FINAL RESULTS:",

        len(final_results)

    )


    return final_results


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":

    print(
        "ARXIV TEST STARTED"
    )


    test_query = (

        "crop disease detection "

        "using deep learning"

    )


    results = search_arxiv(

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

            "arXiv ID:",

            result.get(

                "arxiv_id",

                ""

            )

        )
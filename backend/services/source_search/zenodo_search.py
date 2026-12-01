import os
import sys
import time
import re
import html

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

from dotenv import load_dotenv

from services.relevance_scorer import calculate_relevance
from services.global_reranker import global_ollama_rerank


load_dotenv()


# =========================================================
# CONFIG
# =========================================================

ZENODO_API_URL = "https://zenodo.org/api/records"

ZENODO_ACCESS_TOKEN = os.getenv(
    "ZENODO_ACCESS_TOKEN"
)

MAX_RETRIES = 3
RETRY_DELAY = 2


# =========================================================
# PIPELINE CONFIG
# =========================================================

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
# CLEAN HTML TEXT
# =========================================================

def clean_text(value):

    if not isinstance(
        value,
        str
    ):
        return ""


    value = html.unescape(
        value
    )


    value = re.sub(
        r"<[^>]+>",
        " ",
        value
    )


    value = re.sub(
        r"\s+",
        " ",
        value
    )


    return value.strip()


# =========================================================
# EXTRACT AUTHORS
# =========================================================

def extract_authors(metadata):

    creators = (
        metadata.get(
            "creators",
            []
        )
        or []
    )


    if not isinstance(
        creators,
        list
    ):
        return []


    authors = []


    for creator in creators:

        if not isinstance(
            creator,
            dict
        ):
            continue


        name = (
            creator.get(
                "name"
            )
            or ""
        )


        if not isinstance(
            name,
            str
        ):
            continue


        name = name.strip()


        if name:

            authors.append(
                {
                    "name": name
                }
            )


    return authors


# =========================================================
# EXTRACT RESOURCE TYPE
# =========================================================

def extract_resource_type(metadata):

    resource_type = (
        metadata.get(
            "resource_type"
        )
        or {}
    )


    if isinstance(
        resource_type,
        dict
    ):

        return (

            resource_type.get(
                "title"
            )

            or

            resource_type.get(
                "type"
            )

            or

            "dataset"
        )


    if isinstance(
        resource_type,
        str
    ):

        return resource_type.strip()


    return "dataset"


# =========================================================
# EXTRACT DOI
# =========================================================

def extract_doi(metadata):

    doi = (
        metadata.get(
            "doi"
        )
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


    return doi


# =========================================================
# EXTRACT RECORD URL
# =========================================================

def extract_url(record):

    links = (
        record.get(
            "links",
            {}
        )
        or {}
    )


    if isinstance(
        links,
        dict
    ):

        for key in (
            "self_html",
            "latest_html",
            "self"
        ):

            url = links.get(
                key
            )


            if isinstance(
                url,
                str
            ):

                url = url.strip()


                if url:

                    return url


    record_id = (
        record.get(
            "id"
        )
        or ""
    )


    if record_id:

        return (
            f"https://zenodo.org/records/"
            f"{record_id}"
        )


    return ""


# =========================================================
# SAFE MAX RESULTS
# =========================================================

def validate_max_results(max_results):

    try:

        max_results = int(
            max_results
        )


    except (
        TypeError,
        ValueError
    ):

        max_results = RAW_RESULTS


    if max_results <= 0:

        max_results = RAW_RESULTS


    return min(
        max_results,
        100
    )


# =========================================================
# SEARCH ZENODO
# =========================================================

def search_zenodo(

    query,

    max_results=RAW_RESULTS,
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
            "ZENODO EMPTY QUERY"
        )

        return []


    search_query = " ".join(
        phrases
    ).strip()


    if not search_query:

        print(
            "ZENODO EMPTY SEARCH QUERY"
        )

        return []


    # =====================================================
    # VALIDATE RESULTS
    # =====================================================

    max_results = validate_max_results(
        max_results
    )


    # =====================================================
    # REQUEST PARAMETERS
    # =====================================================

    params = {

        "q":
            search_query,

        "size":
            max_results
    }


    headers = {

        "Accept":
            "application/json",

        "User-Agent":
            "InnovaAI/1.0"
    }


    if ZENODO_ACCESS_TOKEN:

        headers[
            "Authorization"
        ] = (

            f"Bearer "
            f"{ZENODO_ACCESS_TOKEN}"
        )


    timeout = httpx.Timeout(

        connect=10.0,

        read=30.0,

        write=20.0,

        pool=10.0
    )


    response = None


    # =====================================================
    # ZENODO REQUEST WITH RETRIES
    # =====================================================

    for attempt in range(

        1,

        MAX_RETRIES + 1

    ):


        try:

            print(

                f"\nZENODO REQUEST: "
                f"attempt "
                f"{attempt}/"
                f"{MAX_RETRIES}"

            )


            with httpx.Client(

                headers=headers,

                timeout=timeout

            ) as client:


                response = client.get(

                    ZENODO_API_URL,

                    params=params

                )


            print(

                "ZENODO STATUS:",

                response.status_code

            )


            print(

                "ZENODO QUERY:",

                search_query

            )


            # =================================================
            # RATE LIMIT
            # =================================================

            if response.status_code == 429:


                print(
                    "ZENODO RATE LIMIT"
                )


                if attempt < MAX_RETRIES:


                    retry_after = (

                        response.headers.get(
                            "Retry-After"
                        )

                    )


                    try:

                        wait_time = (

                            float(
                                retry_after
                            )

                            if retry_after

                            else

                            RETRY_DELAY * attempt
                        )


                    except ValueError:

                        wait_time = (

                            RETRY_DELAY * attempt
                        )


                    print(

                        f"ZENODO RETRYING "
                        f"AFTER "
                        f"{wait_time} "
                        f"SECONDS"

                    )


                    time.sleep(
                        wait_time
                    )


                    continue


                return []


            # =================================================
            # SUCCESS
            # =================================================

            response.raise_for_status()

            break


        except httpx.TimeoutException:


            print(
                "ZENODO TIMEOUT"
            )


            if attempt < MAX_RETRIES:


                wait_time = (

                    RETRY_DELAY * attempt
                )


                time.sleep(
                    wait_time
                )


                continue


            return []


        except httpx.HTTPError as e:


            print(

                "ZENODO HTTP ERROR:",

                e

            )


            if attempt < MAX_RETRIES:


                wait_time = (

                    RETRY_DELAY * attempt
                )


                time.sleep(
                    wait_time
                )


                continue


            return []


        except Exception as e:


            print(

                "ZENODO UNKNOWN ERROR:",

                e

            )


            return []


    # =====================================================
    # RESPONSE SAFETY
    # =====================================================

    if response is None:

        print(
            "ZENODO NO RESPONSE"
        )

        return []


    # =====================================================
    # PARSE JSON
    # =====================================================

    try:

        data = response.json()


    except ValueError:


        print(
            "ZENODO INVALID JSON RESPONSE"
        )

        return []


    # =====================================================
    # GET RAW RECORDS
    # =====================================================

    records = (

        data.get(
            "hits",
            {}
        )

        .get(
            "hits",
            []
        )
    )


    if not isinstance(
        records,
        list
    ):

        print(
            "ZENODO INVALID RESULTS FORMAT"
        )

        return []


    print(

        "ZENODO RAW RESULT COUNT:",

        len(records)

    )


    if not records:

        return []


    # =====================================================
    # DETERMINISTIC RELEVANCE SCORING
    # =====================================================

    results = []

    seen_ids = set()


    for record in records:


        if not isinstance(
            record,
            dict
        ):
            continue


        # =================================================
        # RECORD ID
        # =================================================

        record_id = (

            record.get(
                "id"
            )
            or ""
        )


        record_id = str(
            record_id
        ).strip()


        if record_id:


            if record_id in seen_ids:

                continue


            seen_ids.add(
                record_id
            )


        # =================================================
        # METADATA
        # =================================================

        metadata = (

            record.get(
                "metadata",
                {}
            )
            or {}
        )


        if not isinstance(
            metadata,
            dict
        ):
            continue


        # =================================================
        # TITLE
        # =================================================

        title = clean_text(

            metadata.get(
                "title"
            )
            or ""

        )


        if not title:

            continue


        # =================================================
        # DESCRIPTION
        # =================================================

        description = clean_text(

            metadata.get(
                "description"
            )
            or ""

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

                "ZENODO RANKING ERROR:",

                title,

                e

            )


            relevance_score = 0


        print(

            "ZENODO CANDIDATE:",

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
                "ZENODO FILTERED:",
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
                "zenodo",

            "zenodo_id":
                record_id,

            "title":
                title,

            "description":
                description,

            "authors":
                extract_authors(
                    metadata
                ),

            "url":
                extract_url(
                    record
                ),

            "doi":
                extract_doi(
                    metadata
                ),

            "keywords":
                metadata.get(
                    "keywords",
                    []
                )
                or [],

            "publication_date":
                metadata.get(
                    "publication_date"
                )
                or "",

            "resource_type":
                extract_resource_type(
                    metadata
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

        key=lambda x:

            float(

                x.get(
                    "relevance_score",
                    0
                )
            ),

        reverse=True
    )


    print(

        "ZENODO SEMANTIC RESULTS:",

        len(results)

    )


    if not results:

        return []

    # =====================================================
    # MASTER SEARCH: SKIP SOURCE-LEVEL OLLAMA
    # =====================================================

    if skip_semantic_filter:

        print(
            "ZENODO SOURCE OLLAMA SKIPPED"
        )

        return results[:max_results]
    # =====================================================
    # SELECT TOP RESULTS FOR OLLAMA
    # =====================================================

    ollama_results = results[
        :OLLAMA_RESULTS
    ]


    print(

        "ZENODO RESULTS SENT TO OLLAMA:",

        len(ollama_results)

    )


    if not ollama_results:

        return []


    # =====================================================
    # GLOBAL OLLAMA RERANKING
    # =====================================================

    print(

        "\nZENODO STARTING "
        "GLOBAL OLLAMA RERANKING"

    )


    try:

        reranked_results = (

    global_ollama_rerank(

        ollama_results,

        top_k=len(
            ollama_results
        )
    )
)

    except Exception as e:


        print(

            "ZENODO GLOBAL "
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
    # CHECK OLLAMA RESPONSE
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

        "ZENODO OLLAMA AVAILABLE:",

        ollama_available

    )


    # =====================================================
    # FALLBACK
    # =====================================================

    if not ollama_available:


        print(

            "ZENODO GLOBAL RERANKER "
            "UNAVAILABLE - "
            "KEEPING DETERMINISTIC SCORES"

        )


        final_results = ollama_results


        for result in final_results:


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


        final_results = reranked_results


        for result in final_results:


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


    # =====================================================
    # FINAL SORT
    # =====================================================

    final_results.sort(

        key=lambda x:

            float(

                x.get(
                    "relevance_score",
                    0
                )
            ),

        reverse=True
    )


    # =====================================================
    # FINAL TOP RESULTS
    # =====================================================

    final_results = final_results[
        :FINAL_RESULTS
    ]


    print(

        "\nZENODO FINAL RESULTS:",

        len(final_results)

    )


    return final_results


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":


    print(
        "ZENODO TEST STARTED"
    )


    test_query = (

        "crop disease detection "
        "using deep learning"

    )


    results = search_zenodo(

        test_query,

        max_results=RAW_RESULTS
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
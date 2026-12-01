
import os
import re
import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from dotenv import load_dotenv
from kaggle.api.kaggle_api_extended import KaggleApi

from services.relevance_scorer import calculate_relevance


# =========================================================
# LOAD ENVIRONMENT
# =========================================================

load_dotenv()


# =========================================================
# CONFIG
# =========================================================

RAW_RESULTS = 50
SEMANTIC_MIN_SCORE = 5
FINAL_RESULTS = 10
MAX_PAGES = 3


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

            if phrase and phrase not in phrases:
                phrases.append(phrase)

        return phrases

    return []


def build_kaggle_queries(phrases):

    queries = []
    seen = set()

    def add_query(query):
        query = query.strip()
        key = query.lower()

        if query and key not in seen:
            seen.add(key)
            queries.append(query)

    for phrase in phrases:

        words = re.findall(r"[A-Za-z0-9]+", phrase)

        # Original phrase
        add_query(phrase)

        # Three-word and two-word combinations
        for size in (3, 2):
            for start in range(len(words) - size + 1):
                add_query(" ".join(words[start:start + size]))

        # Individual words as fallback
        for word in words:
            add_query(word)

    return queries[:8]


# =========================================================
# SEARCH KAGGLE
# =========================================================

def search_kaggle(
    query,
    max_results=FINAL_RESULTS,
    skip_semantic_filter=False
):

    # =====================================================
    # NORMALIZE QUERY
    # =====================================================

    phrases = normalize_query(query)

    if not phrases:

        print("KAGGLE EMPTY QUERY")

        return []


    print(
        "\nKAGGLE SEARCH PHRASES:",
        phrases
    )


    # =====================================================
    # KAGGLE API REQUEST
    # =====================================================

    try:

        api = KaggleApi()

        api.authenticate()

        all_data = []

        seen_ids = set()

        # -------------------------------------------------
        # SEARCH USING ALL DYNAMIC RESEARCH PHRASES
        # -------------------------------------------------

        search_queries = build_kaggle_queries(phrases)

        print("\nKAGGLE GENERATED QUERIES:", search_queries)

        for phrase in search_queries:

            print(
                "\nKAGGLE SEARCHING:",
                phrase
            )

            for page in range(1, MAX_PAGES + 1):

                print(
                    "KAGGLE FETCHING PAGE:",
                    page
                )

                try:

                    page_data = api.dataset_list(
                        search=phrase,
                        page=page
                    )

                    page_data = list(page_data)

                except Exception as e:

                    print(
                        "KAGGLE QUERY ERROR:",
                        phrase,
                        "PAGE:",
                        page,
                        e
                    )

                    break


                print(
                    "KAGGLE PAGE",
                    page,
                    "RESULTS:",
                    len(page_data)
                )


                # -----------------------------------------
                # COLLECT UNIQUE DATASETS
                # -----------------------------------------

                for dataset in page_data:

                    dataset_id = getattr(
                        dataset,
                        "id",
                        None
                    )

                    if dataset_id is None:
                        continue

                    if dataset_id in seen_ids:
                        continue

                    seen_ids.add(dataset_id)

                    all_data.append(dataset)


                    if len(all_data) >= RAW_RESULTS:
                        break


                if len(all_data) >= RAW_RESULTS:
                    break


                if not page_data:
                    break


            if len(all_data) >= RAW_RESULTS:
                break


        # -------------------------------------------------
        # LIMIT RAW RESULTS
        # -------------------------------------------------

        datasets = all_data[:RAW_RESULTS]

        print(
            "\nKAGGLE RAW UNIQUE RESULT COUNT:",
            len(datasets)
        )


    except Exception as e:

        print(
            "KAGGLE ERROR:",
            e
        )

        return []


    # =====================================================
    # VALIDATE RESULTS
    # =====================================================

    if not datasets:

        print(
            "KAGGLE NO RESULTS"
        )

        return []


    # =====================================================
    # DETERMINISTIC RELEVANCE
    # =====================================================

    results = []

    for dataset in datasets:

        # =================================================
        # TITLE
        # =================================================

        title = (
            getattr(
                dataset,
                "title",
                ""
            )
            or ""
        ).strip()

        if not title:
            continue


        print(
            "PROCESSING DATASET:",
            title
        )


        # =================================================
        # DESCRIPTION
        # =================================================

        description = (
            getattr(
                dataset,
                "description",
                ""
            )
            or ""
        ).strip()


        # =================================================
        # TAGS
        # =================================================

        tags = (
            getattr(
                dataset,
                "tags",
                []
            )
            or []
        )

        if not isinstance(tags, list):
            tags = []


        tag_names = []

        for tag in tags:

            tag_name = getattr(
                tag,
                "name",
                ""
            )

            if tag_name:

                tag_names.append(
                    str(tag_name)
                )


        tag_text = " ".join(tag_names)


        # =================================================
        # SEARCHABLE TEXT
        # =================================================

        searchable_text = (
            f"{title} "
            f"{description} "
            f"{tag_text}"
        )


        # =================================================
        # DETERMINISTIC SCORE
        # =================================================

        try:

            relevance_score = calculate_relevance(
                phrases,
                title,
                searchable_text
            )

        except Exception as e:

            print(
                "KAGGLE RANKING ERROR:",
                title,
                e
            )

            relevance_score = 0


        # =================================================
        # OPTIONAL EARLY FILTER
        # =================================================

        if (
            relevance_score < SEMANTIC_MIN_SCORE
            and not skip_semantic_filter
        ):

            print(
                "KAGGLE FILTERED:",
                title,
                "score=",
                relevance_score
            )

            continue


        # =================================================
        # BUILD RESULT
        # =================================================

        result = {

            "source":
                "kaggle",

            "title":
                title,

            "description":
                description,

            "url":
                getattr(
                    dataset,
                    "url",
                    ""
                ) or "",

            "ref":
                getattr(
                    dataset,
                    "ref",
                    ""
                ) or "",

            "tags":
                tag_names,

            "download_count":
                getattr(
                    dataset,
                    "download_count",
                    0
                ) or 0,

            "vote_count":
                getattr(
                    dataset,
                    "vote_count",
                    0
                ) or 0,

            "usability_rating":
                getattr(
                    dataset,
                    "usability_rating",
                    0
                ) or 0,

            "last_updated":
                getattr(
                    dataset,
                    "last_updated",
                    None
                ),

            "relevance_score":
                float(relevance_score)
        }

        results.append(result)

        print(
            "KAGGLE CANDIDATE:",
            title,
            "score=",
            relevance_score
        )


    # =====================================================
    # DETERMINISTIC SORT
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


    print(
        "\nKAGGLE RANKED RESULTS:",
        len(results)
    )


    # =====================================================
    # RETURN TO MASTER AGGREGATOR
    # =====================================================

    final_results = results[:max_results]

    print(
        "\nKAGGLE RESULTS RETURNED TO MASTER:",
        len(final_results)
    )

    return final_results


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":

    test_query = input(
        "Enter research query: "
    ).strip()

    results = search_kaggle(
        test_query,
        max_results=FINAL_RESULTS,
        skip_semantic_filter=True
    )

    print(
        "\nKAGGLE FINAL RESULTS:",
        len(results)
    )

    for index, result in enumerate(
        results,
        1
    ):

        print(
            f"\n{index}. {result.get('title', '')}"
        )

        print(
            "Relevance:",
            result.get("relevance_score", 0)
        )

        print(
            "URL:",
            result.get("url", "")
        )

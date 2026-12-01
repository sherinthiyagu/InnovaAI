import sys

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
import time

from services.source_search.arxiv_search import search_arxiv
from services.source_search.github_search import search_github
from services.source_search.semantic_scholar_search import (
    search_semantic_scholar
)
from services.source_search.crossref_search import search_crossref
from services.source_search.doaj_search import search_doaj
from services.source_search.openalex_search import search_openalex
from services.source_search.pubmed_search import search_pubmed
from services.source_search.kaggle_search import search_kaggle
from services.source_search.huggingface_search import search_huggingface
from services.source_search.zenodo_search import search_zenodo
from services.source_search.openaire_search import search_openaire


TEST_QUERY = (
    "crop disease detection "
    "using deep learning"
)


def run_test(
    source_name,
    search_function,
    query,
    max_results=10
):
    print("\n" + "=" * 70)
    print(f"TESTING: {source_name.upper()}")
    print("=" * 70)

    start_time = time.perf_counter()

    try:
        results = search_function(
            query,
            max_results=max_results
        )

        elapsed = time.perf_counter() - start_time

        results = results or []

        print("STATUS: SUCCESS")
        print(f"RESULT COUNT: {len(results)}")
        print(f"TIME: {elapsed:.2f} seconds")

        if not results:
            print("WARNING: API succeeded but returned 0 results")
            return {
                "source": source_name,
                "status": "success",
                "count": 0,
                "time": elapsed
            }

        print("\nFIRST 3 RESULTS:")

        for index, result in enumerate(
            results[:3],
            1
        ):
            title = (
                result.get("title")
                or "NO TITLE"
            )

            url = (
                result.get("url")
                or result.get("link")
                or result.get("doi")
                or "NO URL"
            )

            print(f"\n{index}. {title}")
            print(f"   URL: {url}")

        return {
            "source": source_name,
            "status": "success",
            "count": len(results),
            "time": elapsed
        }

    except Exception as e:

        elapsed = time.perf_counter() - start_time

        print("STATUS: FAILED")
        print(f"TIME: {elapsed:.2f} seconds")
        print(f"ERROR: {type(e).__name__}: {e}")

        return {
            "source": source_name,
            "status": "failed",
            "count": 0,
            "time": elapsed,
            "error": str(e)
        }


def main():

    print("\n" + "#" * 70)
    print("INNOVA AI - ALL API HEALTH CHECK")
    print("#" * 70)

    print("\nTEST QUERY:")
    print(TEST_QUERY)

    sources = [
        (
            "arxiv",
            search_arxiv
        ),
        (
            "github",
            search_github
        ),
        (
            "semantic_scholar",
            search_semantic_scholar
        ),
        (
            "crossref",
            search_crossref
        ),
        (
            "doaj",
            search_doaj
        ),
        (
            "openalex",
            search_openalex
        ),
        (
            "pubmed",
            search_pubmed
        ),
        (
            "kaggle",
            search_kaggle
        ),
        (
            "huggingface",
            search_huggingface
        ),
        (
            "zenodo",
            search_zenodo
        ),
        (
            "openaire",
            search_openaire
        )
    ]

    summary = []

    for source_name, search_function in sources:

        result = run_test(
            source_name,
            search_function,
            TEST_QUERY,
            max_results=10
        )

        summary.append(result)

    print("\n\n" + "#" * 70)
    print("FINAL API HEALTH SUMMARY")
    print("#" * 70)

    successful = 0
    failed = 0
    empty = 0

    for result in summary:

        source = result["source"]
        status = result["status"]
        count = result["count"]
        elapsed = result["time"]

        if status == "success" and count > 0:
            symbol = "PASS"
            successful += 1

        elif status == "success" and count == 0:
            symbol = "EMPTY"
            empty += 1

        else:
            symbol = "FAIL"
            failed += 1

        print(
            f"{source:<20} "
            f"{symbol:<8} "
            f"results={count:<3} "
            f"time={elapsed:.2f}s"
        )

    print("\n" + "-" * 70)

    print(
        f"WORKING APIs: {successful}/{len(sources)}"
    )

    print(
        f"EMPTY APIs:   {empty}/{len(sources)}"
    )

    print(
        f"FAILED APIs:  {failed}/{len(sources)}"
    )

    print("-" * 70)

    if failed == 0 and empty == 0:

        print(
            "\nALL APIs PASSED SUCCESSFULLY"
        )

    elif failed == 0:

        print(
            "\nALL APIs RESPONDED, "
            "BUT SOME RETURNED 0 RESULTS"
        )

    else:

        print(
            "\nSOME APIs FAILED"
        )

    print("\nAPI HEALTH CHECK COMPLETED")


if __name__ == "__main__":
    main()

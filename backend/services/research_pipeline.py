from services.master_research_aggregator import run_master_research_search


def run_research_pipeline(research_phrases):

    if not research_phrases:
        print("RESEARCH PIPELINE EMPTY PHRASES")

        return {
            "results": [],
            "total_resources": 0
        }

    print("\nRESEARCH PIPELINE STARTED")

    print("RESEARCH PHRASES:")

    for index, phrase in enumerate(
        research_phrases,
        1
    ):
        print(
            f"{index}. {phrase}"
        )

    try:

        pipeline_result = run_master_research_search(
            research_phrases
        )

    except Exception as e:

        print(
            "MASTER RESEARCH PIPELINE ERROR:",
            e
        )

        return {
            "results": [],
            "total_resources": 0
        }

    if not isinstance(
        pipeline_result,
        dict
    ):

        print(
            "MASTER PIPELINE RETURN FORMAT ERROR"
        )

        return {
            "results": [],
            "total_resources": 0
        }

    results = pipeline_result.get(
        "results",
        []
    )

    total_resources = pipeline_result.get(
        "total_resources",
        0
    )

    results = results[:20]

    print(
        "MASTER TOTAL ANALYZED RESOURCES:",
        total_resources
    )

    print(
        "MASTER PIPELINE FINAL RESULT COUNT:",
        len(results)
    )

    print(
        "RESEARCH PIPELINE COMPLETED"
    )

    return {
        "results": results,
        "total_resources": total_resources
    }
from concurrent.futures import ThreadPoolExecutor, as_completed

from services.relevance_scorer import calculate_relevance
from services.query_optimizer import optimize_query
from services.global_reranker import global_ollama_rerank

from services.source_search.crossref_search import search_crossref
from services.source_search.doaj_search import search_doaj
from services.source_search.openalex_search import search_openalex
from services.source_search.pubmed_search import search_pubmed
from services.source_search.kaggle_search import search_kaggle
from services.source_search.huggingface_search import search_huggingface
from services.source_search.zenodo_search import search_zenodo
from services.source_search.openaire_search import search_openaire
from services.source_search.github_search import search_github
from services.source_search.arxiv_search import search_arxiv


FAST_CANDIDATE_LIMIT = 30
FINAL_RESULT_LIMIT = 20
SEARCH_QUERY_LIMIT = 2
SOURCE_RESULT_LIMIT = 15


# =========================================================
# SOURCE OLLAMA BYPASS
# =========================================================

def _source_ollama_bypass(*args, **kwargs):

    results = kwargs.get("results")

    if results is None:

        if len(args) >= 2:
            results = args[1]

        elif len(args) >= 1:
            results = args[0]

    if not isinstance(results, list):
        return []

    for result in results:

        if not isinstance(result, dict):
            continue

        score = float(
            result.get(
                "relevance_score",
                0
            )
            or 0
        )

        result["global_semantic_score"] = score

        result["global_semantic_reason"] = (
            "Source-level Ollama bypassed during master search"
        )

    return sorted(
        results,
        key=lambda item: float(
            item.get(
                "global_semantic_score",
                0
            )
            or 0
        ),
        reverse=True
    )


def _disable_source_ollama():

    import services.source_search.crossref_search as crossref_module
    import services.source_search.doaj_search as doaj_module
    import services.source_search.openalex_search as openalex_module
    import services.source_search.pubmed_search as pubmed_module
    import services.source_search.kaggle_search as kaggle_module
    import services.source_search.huggingface_search as huggingface_module
    import services.source_search.zenodo_search as zenodo_module
    import services.source_search.openaire_search as openaire_module
    import services.source_search.github_search as github_module
    import services.source_search.arxiv_search as arxiv_module
    
    modules = [
        crossref_module,
        doaj_module,
        openalex_module,
        pubmed_module,
        kaggle_module,
        huggingface_module,
        zenodo_module,
        openaire_module,
        github_module,
        arxiv_module
    ]

    disabled_count = 0

    for module in modules:

        if hasattr(
            module,
            "global_ollama_rerank"
        ):

            module.global_ollama_rerank = (
                _source_ollama_bypass
            )

            disabled_count += 1

    print(
        "MASTER SOURCE OLLAMA BYPASS ENABLED:",
        disabled_count
    )


# =========================================================
# MASTER SEARCH
# =========================================================

def run_master_research_search(
    research_query
):

    results = []

    if isinstance(
        research_query,
        (list, tuple)
    ):

        original_query = " ".join(
            str(item).strip()
            for item in research_query
            if str(item).strip()
        )

    else:

        original_query = str(
            research_query
        ).strip()

    if not original_query:

        print(
            "MASTER SEARCH EMPTY QUERY"
        )

        return {
            "results": [],
            "total_resources": 0
        }

    # =====================================================
    # QUERY OPTIMIZATION
    # =====================================================

    try:

        optimized_query_data = optimize_query(
            original_query
        )

    except Exception as e:

        print(
            "QUERY OPTIMIZATION ERROR:",
            e
        )

        optimized_query_data = {}

    research_phrases = (
        optimized_query_data.get(
            "search_queries",
            []
        )
    )

    if not research_phrases:

        research_phrases = [
            original_query
        ]
    research_phrases = research_phrases[:SEARCH_QUERY_LIMIT]

    print(
        "\nMASTER ORIGINAL QUERY:"
    )

    print(
        original_query
    )

    print(
        "\nMASTER OPTIMIZED QUERIES:"
    )

    for index, phrase in enumerate(
        research_phrases,
        1
    ):

        print(
            f"{index}. {phrase}"
        )

    # =====================================================
    # DISABLE SOURCE-LEVEL OLLAMA
    # =====================================================

    _disable_source_ollama()

    # =====================================================
    # CROSSREF
    # =====================================================

    def run_crossref():

        output = []

        for phrase in research_phrases:

            try:

                source_results = search_crossref(
                    phrase,
                    max_results=SOURCE_RESULT_LIMIT,
                    skip_semantic_filter=True
                )

                if source_results:
                    output.extend(
                        source_results
                    )

            except Exception as e:

                print(
                    "CROSSREF QUERY ERROR:",
                    e
                )

        return output

    # =====================================================
    # DOAJ
    # =====================================================

    def run_doaj():

        output = []

        for phrase in research_phrases:

            try:

                source_results = search_doaj(
                    phrase,
                    max_results=SOURCE_RESULT_LIMIT,
                    skip_semantic_filter=True
                )

                if source_results:
                    output.extend(
                        source_results
                    )

            except Exception as e:

                print(
                    "DOAJ QUERY ERROR:",
                    e
                )

        return output

    # =====================================================
    # OPENALEX
    # =====================================================

    def run_openalex():

        output = []

        for phrase in research_phrases:

            try:

                source_results = search_openalex(
                    phrase,
                    max_results=SOURCE_RESULT_LIMIT,
                    skip_semantic_filter=True
                )

                if source_results:
                    output.extend(
                        source_results
                    )

            except Exception as e:

                print(
                    "OPENALEX QUERY ERROR:",
                    e
                )

        return output

    # =====================================================
    # PUBMED
    # =====================================================

    def run_pubmed():

        output = []

        for phrase in research_phrases:

            try:

                source_results = search_pubmed(
                    phrase,
                    max_results=SOURCE_RESULT_LIMIT,
                    skip_semantic_filter=True
                )

                if source_results:
                    output.extend(
                        source_results
                    )

            except Exception as e:

                print(
                    "PUBMED QUERY ERROR:",
                    e
                )

        return output

    # =====================================================
    # KAGGLE
    # =====================================================

    def run_kaggle():

        output = []

        for phrase in research_phrases:

            try:

                source_results = search_kaggle(
                    phrase,
                    max_results=SOURCE_RESULT_LIMIT,
                    skip_semantic_filter=True
                )

                if source_results:
                    output.extend(
                        source_results
                    )

            except Exception as e:

                print(
                    "KAGGLE QUERY ERROR:",
                    e
                )

        return output

    # =====================================================
    # HUGGING FACE
    # =====================================================

    def run_huggingface():

        output = []

        for phrase in research_phrases:

            try:

                source_results = search_huggingface(
                    phrase,
                    max_results=SOURCE_RESULT_LIMIT,
                    skip_semantic_filter=True
                )

                if source_results:
                    output.extend(
                        source_results
                    )

            except Exception as e:

                print(
                    "HUGGINGFACE QUERY ERROR:",
                    e
                )

        return output

    # =====================================================
    # ZENODO
    # =====================================================

    def run_zenodo():

        output = []

        for phrase in research_phrases:

            try:

                source_results = search_zenodo(
                    phrase,
                    max_results=SOURCE_RESULT_LIMIT,
                    skip_semantic_filter=True
                )

                if source_results:
                    output.extend(
                        source_results
                    )

            except Exception as e:

                print(
                    "ZENODO QUERY ERROR:",
                    e
                )

        return output

    # =====================================================
    # OPENAIRE
    # =====================================================

    def run_openaire():

        output = []

        for phrase in research_phrases:

            try:

                source_results = search_openaire(
                    phrase,
                    max_results=SOURCE_RESULT_LIMIT,
                    skip_semantic_filter=True
                )

                if source_results:
                    output.extend(
                        source_results
                    )

            except Exception as e:

                print(
                    "OPENAIRE QUERY ERROR:",
                    e
                )

        return output

    # =====================================================
    # GITHUB
    # =====================================================

    def run_github():

        output = []

        for phrase in research_phrases:

            try:

                source_results = search_github(
                    phrase,
                    max_results=SOURCE_RESULT_LIMIT,
                    skip_semantic_filter=True
                )

                if source_results:
                    output.extend(
                        source_results
                    )

            except Exception as e:

                print(
                    "GITHUB QUERY ERROR:",
                    e
                )

        return output

    # =====================================================
    # ARXIV
    # =====================================================

    def run_arxiv():

        output = []

        for phrase in research_phrases:

            try:

                source_results = search_arxiv(
                    phrase,
                    max_results=SOURCE_RESULT_LIMIT,
                    skip_semantic_filter=True
                )

                if source_results:
                    output.extend(
                        source_results
                    )

            except Exception as e:

                print(
                    "ARXIV QUERY ERROR:",
                    e
                )

        return output


    # =====================================================
    # ALL 10 SOURCES
    # =====================================================

    sources = {
        "crossref": run_crossref,
        "doaj": run_doaj,
        "openalex": run_openalex,
        "pubmed": run_pubmed,
        "kaggle": run_kaggle,
        "huggingface": run_huggingface,
        "zenodo": run_zenodo,
        "openaire": run_openaire,
        "github": run_github,
        "arxiv": run_arxiv
    }

    print(
        "\nMASTER RESEARCH SEARCH STARTED"
    )

    # =====================================================
    # RUN ALL SOURCES CONCURRENTLY
    # =====================================================

    with ThreadPoolExecutor(
        max_workers=len(sources)
    ) as executor:

        future_map = {
            executor.submit(function): source
            for source, function in sources.items()
        }

        for future in as_completed(
            future_map
        ):

            source = future_map[future]

            print(
                f"\nFINISHING: {source}"
            )

            try:

                source_results = future.result()

                print(
                    f"{source}: "
                    f"{len(source_results or [])} "
                    f"results"
                )

                if source_results:

                    results.extend(
                        source_results
                    )

            except Exception as e:

                print(
                    f"{source} "
                    f"research failed: {e}"
                )

    # =====================================================
    # RAW RESULT COUNT
    # =====================================================

    raw_resource_count = len(
        results
    )

    print(
        "\nALL API RESULTS COLLECTED:",
        raw_resource_count
    )

    # =====================================================
    # DEDUPLICATION
    # =====================================================

    results = remove_duplicates(
        results
    )

    print(
        "AFTER DEDUPLICATION:",
        len(results)
    )

    total_resources_analyzed = len(
        results
    )

    print(
        "MASTER TOTAL ANALYZED RESOURCES:",
        total_resources_analyzed
    )

    if not results:

        return {
            "results": [],
            "total_resources": 0
        }

    # =====================================================
    # MASTER DETERMINISTIC RERANKING
    # =====================================================

    results = semantic_rerank_results(
        research_phrases,
        results
    )

    print(
        "AFTER DETERMINISTIC RERANKING:",
        len(results)
    )
    
    from collections import Counter

    print(
    "\nSOURCE COUNTS BEFORE CANDIDATE SELECTION:"
)

    print(
    Counter(
        str(result.get("source", "UNKNOWN")).lower()
        for result in results
    )
)  

    # =====================================================
    # KEEP TOP 30
    # =====================================================

    results = rank_master_results(
        results,
        max_results=FAST_CANDIDATE_LIMIT
    )

    print(
        "FAST CANDIDATES:",
        len(results)
    )

    # =====================================================
    # SINGLE FINAL GLOBAL OLLAMA
    # =====================================================

    print(
        "\nMASTER STARTING SINGLE GLOBAL OLLAMA"
    )

    try:

        results = global_ollama_rerank(
            results,
            top_k=FINAL_RESULT_LIMIT
        )

    except Exception as e:

        print(
            "MASTER GLOBAL RERANKER ERROR:",
            e
        )

    # =====================================================
    # FINAL TOP 20
    # =====================================================

    final_results = rank_master_results(
        results,
        max_results=FINAL_RESULT_LIMIT
    )

    # =====================================================
    # FINAL DEBUG
    # =====================================================

    print(
        "\nFINAL MASTER RESULTS DEBUG:"
    )

    for index, result in enumerate(
        final_results,
        1
    ):

        print(
            index,
            result.get("title"),
            "relevance_score=",
            "source=",
            result.get("source"),
            result.get("relevance_score"),
            "global_semantic_score=",
            result.get("global_semantic_score"),
            "final_score=",
            result.get("global_final_score")
        )

    print(
        "\nMASTER TOTAL ANALYZED RESOURCES:",
        total_resources_analyzed
    )

    print(
        "MASTER FINAL RESULT COUNT:",
        len(final_results)
    )

    print(
        "MASTER PIPELINE COMPLETED"
    )

    return {
        "results": final_results,
        "total_resources": total_resources_analyzed
    }

# =========================================================
# MASTER DETERMINISTIC RERANKING
# =========================================================

def semantic_rerank_results(
    research_phrases,
    results
):
    print(
        "\nSTARTING FINAL "
        "DETERMINISTIC RERANKING"
    )

    reranked_results = []

    for index, result in enumerate(results, 1):

        title = result.get("title") or ""
        description = result.get("description") or ""

        print(
            f"DETERMINISTIC RERANKING "
            f"{index}/{len(results)}"
        )

        try:
            semantic_score = calculate_relevance(
                research_phrases,
                title,
                description
            )

            result["relevance_score"] = semantic_score

        except Exception as e:
            print("SEMANTIC RERANK ERROR:", e)
            result.setdefault("relevance_score", 0)

        reranked_results.append(result)

    print("FINAL DETERMINISTIC RERANKING COMPLETED")

    return reranked_results
# =========================================================
# REMOVE DUPLICATES
# =========================================================

def remove_duplicates(
    results
):

    unique_results = []

    seen_dois = set()
    seen_urls = set()
    seen_titles = set()

    for result in results:

        doi = (
            result.get("doi")
            or ""
        ).strip().lower()

        title = (
            result.get("title")
            or ""
        ).strip().lower()

        normalized_title = " ".join(
            title.split()
        )

        url = (
            result.get("url")
            or ""
        ).strip().lower()

        is_duplicate = False

        if doi and doi in seen_dois:

            is_duplicate = True

        elif url and url in seen_urls:

            is_duplicate = True

        elif (
            normalized_title
            and normalized_title in seen_titles
        ):

            is_duplicate = True

        if is_duplicate:

            print(
                "DUPLICATE REMOVED:",
                result.get(
                    "title",
                    ""
                )
            )

            continue

        if doi:

            seen_dois.add(
                doi
            )

        if url:

            seen_urls.add(
                url
            )

        if normalized_title:

            seen_titles.add(
                normalized_title
            )

        unique_results.append(
            result
        )

    return unique_results


# =========================================================
# MASTER RANKING
# =========================================================

def rank_master_results(
    results,
    max_results=20
):

    def get_score(item):

        # After global Ollama reranking,
        # use the final combined score.
        final_score = item.get(
            "global_final_score"
        )

        if final_score is not None:

            try:
                return float(final_score)

            except (
                TypeError,
                ValueError
            ):
                pass

        # Before global reranking,
        # use deterministic relevance score.
        relevance_score = item.get(
            "relevance_score",
            0
        )

        try:

            return float(
                relevance_score
            )

        except (
            TypeError,
            ValueError
        ):

            return 0

    results.sort(
        key=get_score,
        reverse=True
    )

    return results[
        :max_results
    ]
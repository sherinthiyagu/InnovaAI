
import requests

from services.relevance_scorer import calculate_relevance


# =========================================================
# CONFIG
# =========================================================

GITHUB_API_URL = "https://api.github.com/search/repositories"

SEMANTIC_MIN_SCORE = 40
FINAL_RESULTS = 10
DISCOVERY_QUERY_LIMIT = 5


# =========================================================
# BUILD SHORTER SEARCH QUERIES
# =========================================================

def build_github_queries(query):

    words = query.split()

    if not words:
        return []

    queries = []
    seen = set()

    def add_query(value):

        value = value.strip()
        normalized = value.lower()

        if value and normalized not in seen:
            seen.add(normalized)
            queries.append(value)

    # Original query
    add_query(query)

    # Three-word combinations
    if len(words) >= 3:

        positions = [
            0,
            max(0, (len(words) - 3) // 2),
            len(words) - 3
        ]

        for start in positions:
            add_query(" ".join(words[start:start + 3]))

    # Two-word combinations
    if len(words) >= 2:

        positions = [
            0,
            len(words) - 2
        ]

        for start in positions:
            add_query(" ".join(words[start:start + 2]))

    return queries[:DISCOVERY_QUERY_LIMIT]


# =========================================================
# GITHUB SEARCH
# =========================================================

def search_github(
    query,
    max_results=FINAL_RESULTS,
    skip_semantic_filter=False
):

    print("\n" + "=" * 70)
    print("GITHUB SEARCH")
    print("=" * 70)

    print(f"GITHUB ORIGINAL QUERY: {query}")

    discovery_queries = build_github_queries(query)

    print(f"GITHUB SEARCH VARIANTS: {discovery_queries}")

    repositories = {}
    session = requests.Session()

    # =====================================================
    # SEARCH ALL QUERY VARIANTS
    # =====================================================

    for search_query in discovery_queries:

        params = {
            "q": search_query,
            "per_page": min(max_results, 100),
            "sort": "updated",
            "order": "desc"
        }

        try:

            response = session.get(
                GITHUB_API_URL,
                params=params,
                timeout=30
            )

            print(
                f"GITHUB STATUS ({search_query}): "
                f"{response.status_code}"
            )

            if response.status_code != 200:

                print(
                    f"GITHUB QUERY FAILED: {search_query}"
                )

                continue

            data = response.json()

            items = data.get("items", [])

            print(
                f"GITHUB RESULTS ({search_query}): "
                f"{len(items)}"
            )

            for repo in items:

                repo_id = repo.get("id")

                if repo_id:
                    repositories[repo_id] = repo

        except Exception as e:

            print(
                f"GITHUB ERROR ({search_query}): {e}"
            )

            continue

    repositories = list(repositories.values())

    print(
        f"GITHUB TOTAL UNIQUE RAW RESULTS: "
        f"{len(repositories)}"
    )

    if not repositories:
        return []

    # =====================================================
    # DETERMINISTIC RELEVANCE SCORING
    # =====================================================

    semantic_results = []

    for repo in repositories:

        title = repo.get("name") or ""

        description = repo.get("description") or ""

        topics = repo.get("topics") or []

        full_description = (
            f"{description} {' '.join(topics)}"
        ).strip()

        try:

            relevance_score = calculate_relevance(
                [query],
                title,
                full_description
            )

        except Exception as e:

            print(
                f"GITHUB RELEVANCE ERROR "
                f"for {title}: {e}"
            )

            relevance_score = 0

        repo["relevance_score"] = relevance_score

        print(
            f"GITHUB SCORE: "
            f"{title} -> {relevance_score}"
        )

        if (
            relevance_score < SEMANTIC_MIN_SCORE
            and not skip_semantic_filter
        ):
            continue

        semantic_results.append(repo)

    print(
        f"GITHUB SEMANTIC RESULTS: "
        f"{len(semantic_results)}"
    )

    if not semantic_results:
        return []

    # =====================================================
    # SORT BY DETERMINISTIC RELEVANCE
    # =====================================================

    semantic_results.sort(
        key=lambda item: item.get(
            "relevance_score",
            0
        ),
        reverse=True
    )

    # =====================================================
    # NORMALIZE FOR MASTER PIPELINE
    # =====================================================

    normalized_results = []

    for repo in semantic_results[:max_results]:

        normalized_results.append({

            "title": repo.get("name") or "",

            "description": repo.get("description") or "",

            "url": repo.get("html_url") or "",

            "source": "GitHub",

            "source_type": "github",

            "resource_type": "repository",

            "query": query,

            "relevance_score": repo.get(
                "relevance_score",
                0
            ),

            "github_id": repo.get("id"),

            "full_name": repo.get("full_name"),

            "owner": (
                repo.get("owner") or {}
            ).get("login"),

            "stars": repo.get(
                "stargazers_count",
                0
            ),

            "forks": repo.get(
                "forks_count",
                0
            ),

            "language": repo.get("language"),

            "topics": repo.get("topics", []),

            "updated_at": repo.get("updated_at"),

        })

    print(
        f"GITHUB RESULTS RETURNED TO MASTER: "
        f"{len(normalized_results)}"
    )

    # Master pipeline performs global Ollama reranking.
    return normalized_results

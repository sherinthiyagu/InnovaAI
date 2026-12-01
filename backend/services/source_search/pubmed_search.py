# =========================================================
# PUBMED SEARCH + DETERMINISTIC RANKING + OLLAMA RERANKING
# KAGGLE NOTEBOOK VERSION
# =========================================================

import re
import json
import requests
import xml.etree.ElementTree as ET

from typing import Any, Dict, List, Union


# =========================================================
# CONFIG
# =========================================================

PUBMED_SEARCH_URL = (
    "https://eutils.ncbi.nlm.nih.gov/"
    "entrez/eutils/esearch.fcgi"
)

PUBMED_FETCH_URL = (
    "https://eutils.ncbi.nlm.nih.gov/"
    "entrez/eutils/efetch.fcgi"
)

# Optional Ollama configuration.
# Set ENABLE_OLLAMA = False in Kaggle if no Ollama server exists.
ENABLE_OLLAMA = False

OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2"

RAW_RESULTS = 50
OLLAMA_RESULTS = 15
FINAL_RESULTS = 10

SEMANTIC_MIN_SCORE = 40

DETERMINISTIC_WEIGHT = 0.40
GLOBAL_WEIGHT = 0.60

REQUEST_TIMEOUT = 30


# =========================================================
# NORMALIZE QUERY
# =========================================================

def normalize_query(
    query: Union[str, List[str], tuple]
) -> List[str]:
    """
    Convert the input query into a clean list of phrases.
    """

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
# TOKENIZE TEXT
# =========================================================

def tokenize_text(text: str) -> List[str]:
    """
    Convert text into lowercase searchable words.
    """

    if not isinstance(text, str):
        return []

    return re.findall(
        r"[a-zA-Z0-9]+",
        text.lower()
    )


# =========================================================
# DETERMINISTIC RELEVANCE SCORER
# =========================================================

def calculate_relevance(
    phrases: List[str],
    title: str,
    description: str,
    use_ollama: bool = False
) -> float:
    """
    Standalone deterministic relevance scorer.

    Score range: 0-100.

    Priority:
        - Exact phrase matches
        - Title keyword matches
        - Description keyword matches
        - Query coverage
    """

    if not phrases:
        return 0.0

    query_text = " ".join(
        phrases
    ).strip().lower()

    if not query_text:
        return 0.0

    title = (
        title
        or ""
    ).lower()

    description = (
        description
        or ""
    ).lower()

    query_words = list(
        dict.fromkeys(
            tokenize_text(query_text)
        )
    )

    if not query_words:
        return 0.0

    score = 0.0

    # -----------------------------------------------------
    # Exact full-query match
    # -----------------------------------------------------

    if query_text in title:
        score += 45

    elif query_text in description:
        score += 25

    # -----------------------------------------------------
    # Individual phrase matches
    # -----------------------------------------------------

    for phrase in phrases:

        phrase = phrase.strip().lower()

        if not phrase:
            continue

        if phrase in title:
            score += 20

        elif phrase in description:
            score += 10

    # -----------------------------------------------------
    # Keyword matches
    # -----------------------------------------------------

    title_matches = sum(
        1
        for word in query_words
        if word in title
    )

    description_matches = sum(
        1
        for word in query_words
        if word in description
    )

    title_coverage = (
        title_matches / len(query_words)
    )

    description_coverage = (
        description_matches / len(query_words)
    )

    # Title is more important
    score += title_coverage * 25

    # Description provides additional relevance
    score += description_coverage * 20

    # -----------------------------------------------------
    # Combined query coverage
    # -----------------------------------------------------

    searchable_text = (
        title
        + " "
        + description
    )

    total_matches = sum(
        1
        for word in query_words
        if word in searchable_text
    )

    overall_coverage = (
        total_matches / len(query_words)
    )

    score += overall_coverage * 10

    # -----------------------------------------------------
    # Normalize score
    # -----------------------------------------------------

    return round(
        min(score, 100.0),
        2
    )


# =========================================================
# OPTIONAL OLLAMA GLOBAL RERANKER
# =========================================================

def global_ollama_rerank(
    query: str,
    results: List[Dict[str, Any]],
    top_k: int = OLLAMA_RESULTS
) -> List[Dict[str, Any]]:
    """
    Optional Ollama reranker.

    Returns the original result objects with:

        global_semantic_score
        global_semantic_reason

    If Ollama is unavailable, returns [] so that the
    deterministic fallback can be used.
    """

    if not ENABLE_OLLAMA:

        print(
            "OLLAMA DISABLED"
        )

        return []

    if not results:

        return []

    candidates = []

    for index, result in enumerate(
        results,
        start=1
    ):

        candidates.append(
            {
                "index": index,
                "title": result.get(
                    "title",
                    ""
                ),
                "description": result.get(
                    "description",
                    ""
                )[:1500]
            }
        )

    prompt = f"""
You are a scientific search relevance reranker.

User query:
{query}

Evaluate each candidate according to semantic relevance.

Return ONLY valid JSON in exactly this format:

[
    {{
        "index": 1,
        "score": 0,
        "reason": "short explanation"
    }}
]

Score must be between 0 and 100.

Candidates:

{json.dumps(candidates, ensure_ascii=False)}
"""

    try:

        response = requests.post(

            OLLAMA_URL,

            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False,
                "format": "json",
                "options": {
                    "temperature": 0
                }
            },

            timeout=REQUEST_TIMEOUT
        )

        response.raise_for_status()

        data = response.json()

        raw_response = data.get(
            "response",
            ""
        )

        if not raw_response:

            return []

        scores = json.loads(
            raw_response
        )

        if not isinstance(scores, list):

            return []

        score_map = {}

        for item in scores:

            if not isinstance(item, dict):
                continue

            index = item.get(
                "index"
            )

            if not isinstance(index, int):
                continue

            score_map[index] = {

                "score": float(
                    item.get(
                        "score",
                        0
                    )
                    or 0
                ),

                "reason": str(
                    item.get(
                        "reason",
                        ""
                    )
                    or ""
                )
            }

        reranked_results = []

        for index, result in enumerate(
            results,
            start=1
        ):

            new_result = result.copy()

            semantic_data = score_map.get(
                index,
                {}
            )

            semantic_score = float(
                semantic_data.get(
                    "score",
                    0
                )
                or 0
            )

            semantic_score = max(
                0.0,
                min(
                    semantic_score,
                    100.0
                )
            )

            new_result[
                "global_semantic_score"
            ] = round(
                semantic_score,
                2
            )

            new_result[
                "global_semantic_reason"
            ] = semantic_data.get(
                "reason",
                ""
            )

            reranked_results.append(
                new_result
            )

        return reranked_results[:top_k]

    except Exception as e:

        print(
            "OLLAMA RERANKER ERROR:",
            e
        )

        return []


# =========================================================
# SAFE XML TEXT EXTRACTION
# =========================================================

def get_element_text(
    element
) -> str:
    """
    Extract all text, including nested XML tags.
    """

    if element is None:
        return ""

    return "".join(
        element.itertext()
    ).strip()


# =========================================================
# EXTRACT ARTICLE TITLE
# =========================================================

def extract_article_title(
    article
) -> str:

    title_element = article.find(
        ".//ArticleTitle"
    )

    return get_element_text(
        title_element
    )


# =========================================================
# EXTRACT ABSTRACT
# =========================================================

def extract_abstract(
    article
) -> str:

    abstract_parts = []

    abstract_elements = article.findall(
        ".//Abstract/AbstractText"
    )

    for abstract_element in abstract_elements:

        text = get_element_text(
            abstract_element
        )

        if not text:
            continue

        label = abstract_element.get(
            "Label"
        )

        if label:

            abstract_parts.append(
                f"{label}: {text}"
            )

        else:

            abstract_parts.append(
                text
            )

    return " ".join(
        abstract_parts
    ).strip()


# =========================================================
# EXTRACT AUTHORS
# =========================================================

def extract_authors(
    article
) -> List[str]:

    authors = []

    for author in article.findall(
        ".//AuthorList/Author"
    ):

        collective_name = (
            author.findtext(
                "CollectiveName",
                default=""
            )
            or ""
        ).strip()

        if collective_name:

            authors.append(
                collective_name
            )

            continue

        fore_name = (
            author.findtext(
                "ForeName",
                default=""
            )
            or ""
        ).strip()

        last_name = (
            author.findtext(
                "LastName",
                default=""
            )
            or ""
        ).strip()

        full_name = (
            f"{fore_name} {last_name}"
        ).strip()

        if full_name:

            authors.append(
                full_name
            )

    return authors


# =========================================================
# EXTRACT PUBLICATION YEAR
# =========================================================

def extract_publication_year(
    article
) -> str:

    year_element = article.find(
        ".//PubDate/Year"
    )

    if (
        year_element is not None
        and year_element.text
    ):

        return year_element.text.strip()

    medline_date = (
        article.findtext(
            ".//PubDate/MedlineDate",
            default=""
        )
        or ""
    ).strip()

    if medline_date:

        match = re.search(
            r"\d{4}",
            medline_date
        )

        if match:

            return match.group()

    article_date_year = (
        article.findtext(
            ".//ArticleDate/Year",
            default=""
        )
        or ""
    ).strip()

    if article_date_year:

        return article_date_year

    return ""


# =========================================================
# EXTRACT DOI
# =========================================================

def extract_doi(
    article
) -> str:

    for article_id in article.findall(
        ".//ArticleId"
    ):

        id_type = (
            article_id.get(
                "IdType",
                ""
            )
            or ""
        ).lower()

        if id_type == "doi":

            doi = (
                article_id.text
                or ""
            ).strip()

            if doi:

                return doi

    return ""


# =========================================================
# EXTRACT JOURNAL
# =========================================================

def extract_journal(
    article
) -> str:

    journal = (
        article.findtext(
            ".//Journal/Title",
            default=""
        )
        or ""
    ).strip()

    return journal


# =========================================================
# SEARCH PUBMED
# =========================================================

def search_pubmed(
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
            "PUBMED EMPTY QUERY"
        )

        return []

    search_query = " ".join(
        phrases
    ).strip()

    if not search_query:

        print(
            "PUBMED EMPTY SEARCH QUERY"
        )

        return []

    # =====================================================
    # VALIDATE FINAL LIMIT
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
    # SEARCH PARAMETERS
    # =====================================================

    search_params = {

        "db": "pubmed",

        "term": search_query,

        "retmax": RAW_RESULTS,

        "retmode": "json",

        "sort": "relevance"
    }

    # =====================================================
    # SEARCH PUBMED
    # =====================================================

    try:

        search_response = requests.get(

            PUBMED_SEARCH_URL,

            params=search_params,

            timeout=REQUEST_TIMEOUT
        )

        print(
            "PUBMED SEARCH STATUS:",
            search_response.status_code
        )

        print(
            "PUBMED QUERY:",
            search_query
        )

        if search_response.status_code == 429:

            print(
                "PUBMED RATE LIMIT"
            )

            return []

        search_response.raise_for_status()

    except requests.Timeout:

        print(
            "PUBMED SEARCH TIMEOUT"
        )

        return []

    except requests.RequestException as e:

        print(
            "PUBMED SEARCH ERROR:",
            e
        )

        return []

    # =====================================================
    # PARSE SEARCH RESPONSE
    # =====================================================

    try:

        search_data = (
            search_response.json()
        )

    except ValueError:

        print(
            "PUBMED INVALID SEARCH JSON"
        )

        return []

    ids = (

        search_data
        .get(
            "esearchresult",
            {}
        )
        .get(
            "idlist",
            []
        )
    )

    print(
        "PUBMED RAW ID COUNT:",
        len(ids)
    )

    if not ids:

        return []

    # =====================================================
    # FETCH ARTICLE DETAILS
    # =====================================================

    fetch_params = {

        "db": "pubmed",

        "id": ",".join(ids),

        "retmode": "xml"
    }

    try:

        fetch_response = requests.get(

            PUBMED_FETCH_URL,

            params=fetch_params,

            timeout=REQUEST_TIMEOUT
        )

        print(
            "PUBMED FETCH STATUS:",
            fetch_response.status_code
        )

        if fetch_response.status_code == 429:

            print(
                "PUBMED FETCH RATE LIMIT"
            )

            return []

        fetch_response.raise_for_status()

    except requests.Timeout:

        print(
            "PUBMED FETCH TIMEOUT"
        )

        return []

    except requests.RequestException as e:

        print(
            "PUBMED FETCH ERROR:",
            e
        )

        return []

    # =====================================================
    # PARSE XML
    # =====================================================

    try:

        root = ET.fromstring(
            fetch_response.content
        )

    except ET.ParseError as e:

        print(
            "PUBMED XML PARSE ERROR:",
            e
        )

        return []

    # =====================================================
    # PROCESS ARTICLES
    # =====================================================

    results = []

    seen_ids = set()

    for article in root.findall(
        ".//PubmedArticle"
    ):

        # =================================================
        # PUBMED ID
        # =================================================

        pmid_element = article.find(
            ".//PMID"
        )

        pubmed_id = get_element_text(
            pmid_element
        )

        if not pubmed_id:

            continue

        if pubmed_id in seen_ids:

            continue

        seen_ids.add(
            pubmed_id
        )

        # =================================================
        # TITLE
        # =================================================

        title = extract_article_title(
            article
        )

        if not title:

            continue

        # =================================================
        # ABSTRACT
        # =================================================

        abstract = extract_abstract(
            article
        )

        # =================================================
        # AUTHORS
        # =================================================

        authors = extract_authors(
            article
        )

        # =================================================
        # YEAR
        # =================================================

        year = extract_publication_year(
            article
        )

        # =================================================
        # DOI
        # =================================================

        doi = extract_doi(
            article
        )

        # =================================================
        # JOURNAL
        # =================================================

        journal = extract_journal(
            article
        )

        # =================================================
        # DETERMINISTIC RELEVANCE
        # =================================================

        try:

            relevance_score = (
                calculate_relevance(

                    phrases=phrases,

                    title=title,

                    description=abstract,

                    use_ollama=False
                )
            )

        except Exception as e:

            print(
                "PUBMED RANKING ERROR:",
                title,
                e
            )

            relevance_score = 0.0

        print(
            "PUBMED CANDIDATE:",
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
                "PUBMED FILTERED:",
                title,
                "score=",
                relevance_score
            )

            continue

        # =================================================
        # STORE RESULT
        # =================================================

        results.append(
            {

                "source": "pubmed",

                "pubmed_id": pubmed_id,

                "title": title,

                "description": abstract,

                "abstract": abstract,

                "authors": authors,

                "year": year,

                "doi": doi,

                "journal": journal,

                "url": (
                    "https://pubmed.ncbi.nlm.nih.gov/"
                    f"{pubmed_id}/"
                ),

                "relevance_score": float(
                    relevance_score
                )
            }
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
        "PUBMED DETERMINISTIC RESULTS:",
        len(results)
    )

    if not results:

        return []
    # =====================================================
    # MASTER SEARCH: SKIP SOURCE-LEVEL OLLAMA
    # =====================================================

    if skip_semantic_filter:

        print(
            "PUBMED SOURCE OLLAMA SKIPPED"
        )

        return results[:max_results]
    # =====================================================
    # TOP RESULTS FOR OLLAMA
    # =====================================================

    ollama_results = results[
        :OLLAMA_RESULTS
    ]

    print(
        "PUBMED RESULTS SELECTED "
        "FOR GLOBAL RERANKER:",
        len(ollama_results)
    )

    # =====================================================
    # GLOBAL OLLAMA RERANKING
    # =====================================================

    print(
        "\nPUBMED STARTING "
        "GLOBAL OLLAMA RERANKING"
    )

    try:

               reranked_results = global_ollama_rerank(
            ollama_results,
            top_k=len(ollama_results)
        )

    except Exception as e:

        print(
            "PUBMED GLOBAL RERANKER ERROR:",
            e
        )

        reranked_results = []

    # =====================================================
    # CHECK WHETHER OLLAMA WORKED
    # =====================================================

    if not isinstance(
        reranked_results,
        list
    ):

        reranked_results = []

    ollama_available = (

        bool(
            reranked_results
        )

        and any(

            float(
                result.get(
                    "global_semantic_score",
                    0
                )
                or 0
            ) > 0

            for result in reranked_results

            if isinstance(
                result,
                dict
            )
        )
    )

    print(
        "PUBMED OLLAMA AVAILABLE:",
        ollama_available
    )

    # =====================================================
    # FALLBACK: DETERMINISTIC ONLY
    # =====================================================

    if not ollama_available:

        print(
            "PUBMED GLOBAL RERANKER "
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
    # COMBINE DETERMINISTIC + OLLAMA SCORES
    # =====================================================

    else:

        print(
            "PUBMED USING "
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
                or 0
            )

            semantic_score = float(
                result.get(
                    "global_semantic_score",
                    0
                )
                or 0
            )

            semantic_score = max(
                0.0,
                min(
                    semantic_score,
                    100.0
                )
            )

            final_score = (

                deterministic_score
                * DETERMINISTIC_WEIGHT

                +

                semantic_score
                * GLOBAL_WEIGHT
            )

            result[
                "semantic_score"
            ] = round(
                semantic_score,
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

            results.append(
                result
            )

            print(

                "SCORE DEBUG:",

                "deterministic=",
                deterministic_score,

                "semantic=",
                semantic_score,

                "final=",
                final_score
            )

    # =====================================================
    # FINAL SORT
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

    # =====================================================
    # FINAL RESULTS
    # =====================================================

    final_results = results[
        :final_limit
    ]

    print(
        "\nPUBMED FINAL RESULTS:",
        len(final_results)
    )

    return final_results


# =========================================================
# TEST
# =========================================================

if __name__ == "__main__":

    print(
        "PUBMED TEST STARTED"
    )

    test_query = (
        "crop disease detection "
        "using deep learning"
    )

    results = search_pubmed(

        test_query,

        max_results=FINAL_RESULTS
    )

    print(
        "\nRESULTS:",
        len(results)
    )

    for index, result in enumerate(
        results,
        start=1
    ):

        print(
            "\n"
            + "=" * 70
        )

        print(
            f"{index}. "
            f"{result.get('title', '')}"
        )

        print(
            "Final Relevance:",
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
            "Year:",
            result.get(
                "year",
                ""
            )
        )

        print(
            "Journal:",
            result.get(
                "journal",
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
            "PubMed ID:",
            result.get(
                "pubmed_id",
                ""
            )
        )

        print(
            "URL:",
            result.get(
                "url",
                ""
            )
        )
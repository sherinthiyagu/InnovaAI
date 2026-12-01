"""
Quick health check for every research source.

Run from the backend folder (venv active):
    python check_sources.py
    python check_sources.py "your own query here"

It does NOT use Ollama and does NOT touch your database.
Each source gets the same query, 5 results max, and a time limit.
"""

import contextlib
import inspect
import io
import os
import sys
import time
from concurrent.futures import (
    ThreadPoolExecutor,
    TimeoutError as FutureTimeout,
    as_completed,
)

from dotenv import load_dotenv

load_dotenv()

QUERY = (
    sys.argv[1]
    if len(sys.argv) > 1
    else "student dropout prediction machine learning"
)

TIME_LIMIT = 90

from services import master_research_aggregator as aggregator

aggregator._disable_source_ollama()

from services.source_search.arxiv_search import search_arxiv
from services.source_search.github_search import search_github
from services.source_search.semantic_scholar_search import search_semantic_scholar
from services.source_search.crossref_search import search_crossref
from services.source_search.doaj_search import search_doaj
from services.source_search.openalex_search import search_openalex
from services.source_search.pubmed_search import search_pubmed
from services.source_search.kaggle_search import search_kaggle
from services.source_search.huggingface_search import search_huggingface
from services.source_search.zenodo_search import search_zenodo
from services.source_search.openaire_search import search_openaire

SOURCES = {
    "arxiv": search_arxiv,
    "github": search_github,
    "crossref": search_crossref,
    "doaj": search_doaj,
    "openalex": search_openalex,
    "pubmed": search_pubmed,
    "kaggle": search_kaggle,
    "huggingface": search_huggingface,
    "zenodo": search_zenodo,
    "openaire": search_openaire,
    "semantic_scholar": search_semantic_scholar,
}


def check(name, function):
    started = time.time()
    params = inspect.signature(function).parameters
    kwargs = {}

    if "max_results" in params:
        kwargs["max_results"] = 5

    if "skip_semantic_filter" in params:
        kwargs["skip_semantic_filter"] = True

    try:
        results = function(QUERY, **kwargs)
        count = len(results or [])
        error = ""
    except Exception as exc:
        count = 0
        error = f"{type(exc).__name__}: {exc}"[:90]

    return name, count, round(time.time() - started, 1), error


rows = {}

with contextlib.redirect_stdout(io.StringIO()):
    pool = ThreadPoolExecutor(max_workers=len(SOURCES))
    futures = {
        pool.submit(check, name, function): name
        for name, function in SOURCES.items()
    }

    try:
        for future in as_completed(futures, timeout=TIME_LIMIT):
            name, count, seconds, error = future.result()
            rows[name] = (count, seconds, error)
    except FutureTimeout:
        pass

    pool.shutdown(wait=False, cancel_futures=True)

print(f"\nQuery: {QUERY}\n")
print(f"{'SOURCE':<18}{'STATUS':<8}{'RESULTS':<9}{'SECONDS':<9}NOTE")
print("-" * 70)

for name in SOURCES:
    if name not in rows:
        print(f"{name:<18}{'SLOW':<8}{'-':<9}{'>' + str(TIME_LIMIT):<9}no answer in time")
        continue

    count, seconds, error = rows[name]
    status = "FAIL" if error else ("OK" if count else "EMPTY")
    note = error or ("" if count else "no error but 0 results")
    print(f"{name:<18}{status:<8}{count:<9}{seconds:<9}{note}")

working = sum(1 for c, _, e in rows.values() if c and not e)
print("-" * 70)
print(f"Working: {working} of {len(SOURCES)}")
print("(semantic_scholar is not part of the main research pipeline)\n")
sys.stdout.flush()
os._exit(0)

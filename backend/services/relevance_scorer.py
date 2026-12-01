import re
from difflib import SequenceMatcher


def normalize_text(text):
    if not text:
        return ""

    text = str(text).lower()
    text = text.replace("_", " ")
    text = re.sub(r"[^a-z0-9\s-]", " ", text)
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def tokenize(text):
    text = normalize_text(text)

    return re.findall(
        r"\b[a-z0-9][a-z0-9-]*\b",
        text
    )


def token_overlap(query_tokens, text_tokens):
    if not query_tokens:
        return 0.0

    query_set = set(query_tokens)
    text_set = set(text_tokens)

    return (
        len(query_set & text_set)
        / len(query_set)
    ) * 100


def sequence_similarity(query, text):
    if not query or not text:
        return 0.0

    return (
        SequenceMatcher(
            None,
            query,
            text
        ).ratio()
        * 100
    )


def ordered_token_similarity(
    query_tokens,
    text_tokens
):
    if not query_tokens or not text_tokens:
        return 0.0

    query_text = " ".join(query_tokens)
    text_text = " ".join(text_tokens)

    return (
        SequenceMatcher(
            None,
            query_text,
            text_text
        ).ratio()
        * 100
    )


def phrase_match_score(
    query,
    title
):
    query = normalize_text(query)
    title = normalize_text(title)

    if not query or not title:
        return 0.0

    if query == title:
        return 100.0

    if query in title:
        return 100.0

    query_tokens = tokenize(query)
    title_tokens = tokenize(title)

    if not query_tokens:
        return 0.0

    longest_match = 0

    for start in range(len(title_tokens)):
        match_length = 0

        for i in range(
            min(
                len(query_tokens),
                len(title_tokens) - start
            )
        ):
            if query_tokens[i] == title_tokens[start + i]:
                match_length += 1
            else:
                break

        longest_match = max(
            longest_match,
            match_length
        )

    return (
        longest_match
        / len(query_tokens)
    ) * 100


def title_score(
    query,
    title
):
    query_tokens = tokenize(query)
    title_tokens = tokenize(title)

    if not query_tokens:
        return 0.0

    token_score = token_overlap(
        query_tokens,
        title_tokens
    )

    sequence_score = ordered_token_similarity(
        query_tokens,
        title_tokens
    )

    phrase_score = phrase_match_score(
        query,
        title
    )

    exact_score = sequence_similarity(
        normalize_text(query),
        normalize_text(title)
    )

    return (
        token_score * 0.35
        + sequence_score * 0.20
        + phrase_score * 0.30
        + exact_score * 0.15
    )


def description_score(
    query,
    description
):
    query_tokens = tokenize(query)
    description_tokens = tokenize(
        description
    )

    if not query_tokens:
        return 0.0

    token_score = token_overlap(
        query_tokens,
        description_tokens
    )

    sequence_score = ordered_token_similarity(
        query_tokens,
        description_tokens
    )

    return (
        token_score * 0.70
        + sequence_score * 0.30
    )


def quality_score(
    title,
    description
):
    score = 0.0

    title_normalized = normalize_text(
        title
    )

    if len(title_normalized) > 0:
        score += 5.0

    if len(title_normalized.split()) >= 3:
        score += 5.0

    if description:
        score += 5.0

    return score


def calculate_relevance(
    query,
    title,
    description=""
):
    if isinstance(query, list):
        query = " ".join(query)

    query = query or ""
    title = title or ""
    description = description or ""

    query_normalized = normalize_text(
        query
    )

    title_normalized = normalize_text(
        title
    )

    description_normalized = normalize_text(
        description
    )

    if not query_normalized:
        return 0.0

    title_relevance = title_score(
        query_normalized,
        title_normalized
    )

    description_relevance = description_score(
        query_normalized,
        description_normalized
    )

    quality = quality_score(
        title_normalized,
        description_normalized
    )

    score = (
        title_relevance * 0.70
        + description_relevance * 0.25
        + quality * 0.05
    )

    return round(
        max(
            0.0,
            min(
                100.0,
                score
            )
        ),
        2
    )
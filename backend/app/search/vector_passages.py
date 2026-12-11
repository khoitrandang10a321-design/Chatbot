"""Use the indexed article vectors to recover a relevant, verbatim passage."""

import math
import re


def recover_passage(tokens, title_terms, body_terms, candidates, similarities, weights, terms):
    """Rank with both semantic similarity and distinctive words from the source."""
    if similarities is None or len(tokens) < 3:
        return None
    ranked = []
    total = sum(weights.values())
    for row, title, body, similarity in zip(candidates, title_terms, body_terms, similarities):
        common = tokens & body
        strength = sum(weights[token] for token in common) / total
        semantic = float(similarity)
        if len(common) < 3 or strength < .34 or semantic < .42:
            continue
        title_strength = sum(weights[token] for token in tokens & title) / total
        ranked.append((.65 * semantic + .25 * strength + .10 * title_strength, row))
    ranked.sort(key=lambda item: item[0], reverse=True)
    if not ranked or (len(ranked) > 1 and ranked[0][0] - ranked[1][0] < .035):
        return None

    row = ranked[0][1]
    paragraphs = re.split(r"\n(?=\d+\.\s)", row["text"])
    passage = max(paragraphs, key=lambda text: (
        sum(weights[token] for token in tokens & terms(text)) / math.sqrt(max(1, len(terms(text))))
    ))
    return row, passage

"""OOV backoff: map event ids the training vocabulary never saw onto the closest known template.

The train-only vocabulary (``windows.build_vocab``) leaves every template that first appears after
the train period as ``UNK``.  In the BGL test period that is 60% of all tokens, and the RNN's UNK
embedding is trained on almost nothing (0.002% of train tokens), so windows from later periods
collapse into noise.  For the embedding-based clustering we therefore project each unseen event id
to the *known* template whose text is most similar, using character n-gram TF-IDF cosine.

Only template strings are used: the target set is the training vocabulary, the input is the unseen
message's own template text.  No labels, no test-period statistics, and the vocabulary itself is
still the train-only one.
"""
from __future__ import annotations

from collections.abc import Iterable, Mapping

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize


def backoff_map(templates: Mapping[int, str], known: Iterable[int], unknown: Iterable[int],
                ngram_range: tuple[int, int] = (3, 5), min_similarity: float = 0.0
                ) -> tuple[dict[int, int], dict[int, float]]:
    """Return ``({unseen_id: known_id}, {unseen_id: cosine})`` from character n-gram similarity.

    ``known`` is normally the training vocabulary, ``unknown`` every other event id seen in the
    log.  Unknown templates whose best match scores below ``min_similarity`` are left unmapped.
    """
    known = sorted({int(event) for event in known})
    known_set = set(known)
    unknown = sorted({int(event) for event in unknown if int(event) not in known_set})
    if not known or not unknown:
        return {}, {}
    known_text = [str(templates.get(event, "") or "") for event in known]
    unknown_text = [str(templates.get(event, "") or "") for event in unknown]
    if not any(text.strip() for text in known_text):
        return {}, {}
    vectorizer = TfidfVectorizer(analyzer="char_wb", ngram_range=ngram_range, min_df=1,
                                 sublinear_tf=True)
    known_matrix = normalize(vectorizer.fit_transform(known_text))
    unknown_matrix = normalize(vectorizer.transform(unknown_text))
    similarities = (unknown_matrix @ known_matrix.T).toarray()
    best = similarities.argmax(axis=1)
    best_similarity = similarities.max(axis=1)
    mapping = {int(event): known[int(position)]
               for event, position, score in zip(unknown, best, best_similarity)
               if score >= min_similarity}
    scores = {int(event): float(score) for event, score in zip(unknown, best_similarity)}
    return mapping, scores


def apply_backoff(event_ids: np.ndarray, mapping: Mapping[int, int]) -> np.ndarray:
    """Replace every mapped event id in place-safe fashion; unmapped ids are kept."""
    out = np.asarray(event_ids).copy()
    if not mapping or out.size == 0:
        return out
    keys = np.fromiter((int(key) for key in mapping), dtype=np.int64, count=len(mapping))
    values = np.fromiter((int(value) for value in mapping.values()), dtype=np.int64, count=len(mapping))
    order = np.argsort(keys)
    keys, values = keys[order], values[order]
    positions = np.minimum(np.searchsorted(keys, out), len(keys) - 1)
    hit = keys[positions] == out
    out[hit] = values[positions[hit]].astype(out.dtype, copy=False)
    return out

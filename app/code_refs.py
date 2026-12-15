"""Direct inline links to exact files and line ranges in the GitHub repository."""

from __future__ import annotations

import configparser
import html
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_GITHUB_REPO = "https://github.com/nafi-mly/bgl-log-mining-eda-driven"
DEFAULT_BRANCH = "main"


def _normalize_github_remote(raw_url: str) -> str | None:
    url = raw_url.strip()
    if not url:
        return None
    ssh_match = re.match(r"^git@github\.com:([^/]+)/(.+?)(?:\.git)?$", url)
    if ssh_match:
        return f"https://github.com/{ssh_match.group(1)}/{ssh_match.group(2)}"
    https_match = re.match(r"^https?://github\.com/([^/]+)/(.+?)(?:\.git)?/?$", url)
    if https_match:
        return f"https://github.com/{https_match.group(1)}/{https_match.group(2)}"
    return None


@lru_cache(maxsize=1)
def get_github_blob_base() -> str:
    """Resolve https://github.com/<owner>/<repo>/blob/<branch> from env, .git, or default."""
    env_repo = os.environ.get("GITHUB_REPO_URL", "").strip().rstrip("/")
    env_branch = os.environ.get("GITHUB_BRANCH", "").strip()
    if env_repo:
        branch = env_branch or DEFAULT_BRANCH
        return f"{env_repo}/blob/{branch}"

    for candidate_root in (ROOT, ROOT.parent):
        git_dir = candidate_root / ".git"
        git_config = git_dir / "config"
        if git_config.exists():
            parser = configparser.ConfigParser()
            try:
                parser.read(git_config, encoding="utf-8")
                remote_url = parser.get('remote "origin"', "url", fallback="")
                normalized = _normalize_github_remote(remote_url)
                if normalized:
                    branch = env_branch or DEFAULT_BRANCH
                    head_file = git_dir / "HEAD"
                    if not env_branch and head_file.exists():
                        head_txt = head_file.read_text(encoding="utf-8", errors="ignore").strip()
                        if head_txt.startswith("ref: refs/heads/"):
                            branch = head_txt.removeprefix("ref: refs/heads/").strip() or DEFAULT_BRANCH
                    return f"{normalized}/blob/{branch}"
            except Exception:
                pass

    return f"{DEFAULT_GITHUB_REPO}/blob/{env_branch or DEFAULT_BRANCH}"


CODE_TOPICS: dict[str, dict[str, Any]] = {
    "parsing": {
        "title": "Structural Log Line Parser",
        "path": "src/bgllog/parsing.py",
        "lines": (25, 75),
    },
    "masking": {
        "title": "Deterministic Regex Variable Masking",
        "path": "src/bgllog/masking.py",
        "lines": (12, 40),
    },
    "vocab": {
        "title": "Train-Only Vocabulary & Unseen (<UNK>) Policy",
        "path": "src/bgllog/vocab.py",
        "lines": (7, 21),
    },
    "windows": {
        "title": "Non-Overlapping Event Windows (w = 30)",
        "path": "src/bgllog/windowing.py",
        "lines": (8, 41),
    },
    "split": {
        "title": "Chronological 70/15/15 Split at Quiet Gaps",
        "path": "src/bgllog/split.py",
        "lines": (7, 36),
    },
    "gru": {
        "title": "1-Layer GRU Sequence Model",
        "path": "src/bgllog/sequence.py",
        "lines": (16, 26),
    },
    "bigram": {
        "title": "Markov Bigram & Repeat-Last Baselines",
        "path": "src/bgllog/baselines.py",
        "lines": (23, 44),
    },
    "tfidf": {
        "title": "TF-IDF + TruncatedSVD (64-d) Representation",
        "path": "scripts/e4_baselines.py",
        "lines": (100, 111),
    },
    "kmeans": {
        "title": "K-Means Clustering & Validation k Selection",
        "path": "scripts/e5_cluster.py",
        "lines": (248, 280),
    },
    "silhouette": {
        "title": "Silhouette & Internal Geometry Metrics",
        "path": "scripts/e5_cluster.py",
        "lines": (91, 120),
    },
    "nmi": {
        "title": "Normalized Mutual Information & External Alignment",
        "path": "scripts/e5_cluster.py",
        "lines": (80, 89),
    },
    "sanity": {
        "title": "Shuffled-Label Permutation Sanity Check",
        "path": "scripts/e5_cluster.py",
        "lines": (291, 296),
    },
    "random_split": {
        "title": "Scenario D: Random Split Vocabulary Drift Proof",
        "path": "scripts/e7_annex_d_random_split.py",
        "lines": (238, 271),
    },
    "cluster_naming": {
        "title": "Post-Hoc Cluster Inspection & Naming",
        "path": "scripts/e7_annex_e_cluster_naming.py",
        "lines": (87, 112),
    },
    "ablations": {
        "title": "Preprocessing Sensitivity Ablations",
        "path": "scripts/e7_annex_scenarios.py",
        "lines": (213, 257),
    },
    "bursts": {
        "title": "Exploratory Alert Burst & Pre-Alert Overlap Check",
        "path": "scripts/e1_eda.py",
        "lines": (486, 502),
    },
}


def github_url_for(topic_key: str) -> str:
    topic = CODE_TOPICS[topic_key]
    base = get_github_blob_base()
    rel_path = topic["path"]
    start_ln, end_ln = topic["lines"]
    return f"{base}/{rel_path}#L{start_ln}-L{end_ln}"


def code_link(text: str, topic_key: str, active_tab: str = "") -> str:
    """Return a seamless inline underlined link redirecting straight to the GitHub repo."""
    safe_text = html.escape(text)
    if topic_key not in CODE_TOPICS:
        return safe_text
    topic = CODE_TOPICS[topic_key]
    url = github_url_for(topic_key)
    start_ln, end_ln = topic["lines"]
    tooltip = html.escape(f"{topic['path']} (L{start_ln}-L{end_ln}) on GitHub")
    return (
        f'<a href="{html.escape(url)}" target="_blank" rel="noopener noreferrer" '
        f'class="code-link" title="{tooltip}">{safe_text}</a>'
    )

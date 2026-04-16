"""
M5 · Knowledge Prerequisite Graph (Unit 4: Knowledge Representation).

Maintains a directed graph of subject → prerequisites.
When user wants to study Topic X, checks prerequisite gaps and
suggests warm-up tasks to bridge knowledge deficiencies.
"""
from __future__ import annotations

from typing import Any

import networkx as nx


# ── Static prerequisite knowledge base ────────────────────────────────────────
# Edges: (prerequisite → dependent). Read: "to study X, you need Y".
PREREQUISITE_EDGES: list[tuple[str, str]] = [
    # Computer Science
    ("programming_basics",       "data_structures"),
    ("data_structures",          "algorithms"),
    ("algorithms",               "machine_learning"),
    ("linear_algebra",           "machine_learning"),
    ("probability",              "machine_learning"),
    ("calculus",                  "deep_learning"),
    ("machine_learning",         "deep_learning"),
    ("machine_learning",         "nlp"),
    ("linear_algebra",           "nlp"),

    # Digital Image Processing
    ("calculus",                  "dip"),
    ("linear_algebra",           "dip"),
    ("probability",              "dip"),
    ("signal_processing",        "dip"),

    # Database
    ("programming_basics",       "dbms"),
    ("discrete_math",            "dbms"),

    # Networks
    ("programming_basics",       "computer_networks"),
    ("operating_systems",        "computer_networks"),

    # OS
    ("programming_basics",       "operating_systems"),
    ("data_structures",          "operating_systems"),

    # Math foundations
    ("calculus",                  "probability"),
    ("discrete_math",            "algorithms"),
]

# Human-readable names
TOPIC_LABELS: dict[str, str] = {
    "programming_basics":  "Programming Basics",
    "data_structures":     "Data Structures",
    "algorithms":          "Algorithms",
    "machine_learning":    "Machine Learning",
    "linear_algebra":      "Linear Algebra",
    "probability":         "Probability & Statistics",
    "calculus":            "Calculus",
    "deep_learning":       "Deep Learning",
    "nlp":                 "Natural Language Processing",
    "dip":                 "Digital Image Processing",
    "signal_processing":   "Signal Processing",
    "dbms":                "Database Management",
    "discrete_math":       "Discrete Mathematics",
    "computer_networks":   "Computer Networks",
    "operating_systems":   "Operating Systems",
}


class KnowledgeGraph:
    """Prerequisite dependency graph for academic topics."""

    def __init__(self):
        self.graph = nx.DiGraph()
        for prereq, dep in PREREQUISITE_EDGES:
            self.graph.add_edge(prereq, dep)
        # User's "known" topics — starts empty
        self.known_topics: set[str] = set()

    def mark_known(self, topic: str) -> None:
        self.known_topics.add(topic.lower().replace(" ", "_"))

    def _normalize(self, topic_name: str) -> str | None:
        """Fuzzy match a task name to a graph topic."""
        low = topic_name.lower()
        for key in self.graph.nodes:
            label = TOPIC_LABELS.get(key, key).lower()
            if key in low or label in low:
                return key
            # Partial match
            parts = key.split("_")
            if all(p in low for p in parts):
                return key
        # Special aliases
        aliases = {
            "ml": "machine_learning",
            "ai": "machine_learning",
            "dsa": "data_structures",
            "os": "operating_systems",
            "cn": "computer_networks",
            "db": "dbms",
            "digital image": "dip",
        }
        for alias, target in aliases.items():
            if alias in low:
                return target
        return None

    def get_prerequisites(self, topic_name: str) -> list[dict[str, Any]]:
        """Get direct prerequisites for a topic, with gap detection."""
        key = self._normalize(topic_name)
        if not key or key not in self.graph:
            return []

        prereqs = list(self.graph.predecessors(key))
        result = []
        for p in prereqs:
            is_known = p in self.known_topics
            result.append({
                "topic": p,
                "label": TOPIC_LABELS.get(p, p),
                "is_known": is_known,
                "is_gap": not is_known,
                "review_time_mins": 20 if is_known else 45,
            })
        return result

    def suggest_warmup(self, task_name: str, max_suggestions: int = 2) -> list[dict[str, Any]]:
        """Given a study task, suggest prerequisite warmup tasks."""
        prereqs = self.get_prerequisites(task_name)
        gaps = [p for p in prereqs if p["is_gap"]]
        return gaps[:max_suggestions]

    def get_graph_data(self) -> dict[str, Any]:
        """Export graph for frontend visualization."""
        nodes = []
        for node in self.graph.nodes:
            nodes.append({
                "id": node,
                "label": TOPIC_LABELS.get(node, node),
                "known": node in self.known_topics,
            })
        edges = [{"from": u, "to": v} for u, v in self.graph.edges]
        return {"nodes": nodes, "edges": edges}

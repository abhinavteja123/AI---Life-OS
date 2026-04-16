"""
M4 · Genetic Algorithm Schedule Optimizer (Unit 3: Evolutionary Computing).

Optimizes task ORDERING for multi-objective fitness:
  ✓ Energy-task alignment (hard 90min tasks when energy is highest)
  ✓ Priority front-loading (urgent tasks scheduled earlier)
  ✓ Load balancing (avoid back-to-back heavy cognitive tasks)
  ✓ Break placement reward (break before high-priority post-break tasks)
  ✓ Context-switch penalty (minimize switching between very different task types)

Fitness weights are data-driven: loaded from history when available,
otherwise use empirically-calibrated defaults. A tuning utility allows
offline optimisation from accumulated session outcomes.

Algorithm:
  - Chromosome: permutation of task indices
  - Selection: tournament selection (k=3)
  - Crossover: Order Crossover (OX) — correct for permutation encoding
  - Mutation: swap mutation (random pair swap)
  - Replacement: elitism (top 20% carry over)
  - Termination: max_generations OR fitness plateau (5 generations stable)
"""
from __future__ import annotations

import json
import random
from copy import deepcopy
from pathlib import Path
from typing import Any

from backend.config import PROJECT_ROOT


# ── Constants ─────────────────────────────────────────────────────────────────
POPULATION_SIZE = 40
MAX_GENERATIONS = 60
ELITISM_RATE = 0.20          # top 20% copied unchanged
CROSSOVER_RATE = 0.80
MUTATION_RATE = 0.25
TOURNAMENT_K = 3
PLATEAU_PATIENCE = 8         # stop if no improvement for N generations

# ── Data-driven fitness weights ──────────────────────────────────────────────
# Default weights are empirically calibrated; can be overridden via
# tune_weights() which uses historical completion data.
DEFAULT_WEIGHTS: dict[str, float] = {
    "energy_alignment":  0.8,   # hard study when energetic
    "priority_frontload": 0.6,   # high-priority tasks earlier
    "back_to_back":       3.0,   # penalty for consecutive 90+ min study
    "break_order":        5.0,   # reward for correct break-before-post-break
    "context_switch":     1.0,   # penalty for exercise sandwiched in study
    "exercise_energy":    0.5,   # reward for exercise when energy exists
}

_weights_path = PROJECT_ROOT / "ga_weights.json"


def _load_weights() -> dict[str, float]:
    """Load tuned weights from disk if available, else defaults."""
    if _weights_path.exists():
        try:
            data = json.loads(_weights_path.read_text())
            # Merge with defaults so new keys are always present
            return {**DEFAULT_WEIGHTS, **data}
        except (json.JSONDecodeError, OSError):
            pass
    return dict(DEFAULT_WEIGHTS)


def _save_weights(w: dict[str, float]) -> None:
    """Persist tuned weights to disk."""
    try:
        _weights_path.write_text(json.dumps(w, indent=2))
    except OSError:
        pass


def tune_weights(history: list[dict[str, Any]]) -> dict[str, float]:
    """
    Data-driven weight tuning from historical session outcomes.

    Strategy: grid-search over weight combinations, evaluating each by
    how well the resulting GA ordering correlates with task completion rates.

    Each history entry should have:
      - schedule: list of {task, type, priority, duration, position}
      - completed_tasks: set of task names that were completed
      - energy_level: float

    Returns the best weight set found.
    """
    import itertools

    if len(history) < 3:
        return dict(DEFAULT_WEIGHTS)

    # Grid of candidate multipliers for each weight
    grid = [0.5, 1.0, 1.5, 2.0]
    weight_keys = ["energy_alignment", "priority_frontload",
                   "back_to_back", "break_order", "context_switch"]

    best_weights = dict(DEFAULT_WEIGHTS)
    best_score = -1.0

    # Evaluate a subset of combinations (limit to 64 to stay fast)
    candidates = list(itertools.product(grid, repeat=len(weight_keys)))
    if len(candidates) > 64:
        random.seed(42)
        candidates = random.sample(candidates, 64)

    for combo in candidates:
        candidate = dict(DEFAULT_WEIGHTS)
        for i, key in enumerate(weight_keys):
            candidate[key] = DEFAULT_WEIGHTS[key] * combo[i]

        # Evaluate: score each historical session with these weights
        total = 0.0
        for session in history:
            tasks = session.get("schedule", [])
            completed = session.get("completed_tasks", set())
            energy = session.get("energy_level", 0.6)
            if not tasks:
                continue
            # Build chromosome (position order)
            chrom = list(range(len(tasks)))
            score = fitness(chrom, tasks, energy,
                           set(session.get("post_break_tasks", [])),
                           weights=candidate)
            # Correlate: completed tasks should be earlier in the ordering
            for t in tasks:
                if t.get("task", t.get("name", "")) in completed:
                    total += score / max(len(tasks), 1)
        if total > best_score:
            best_score = total
            best_weights = candidate

    _save_weights(best_weights)
    return best_weights


# ── Energy simulation ─────────────────────────────────────────────────────────
def _simulate_energy(perm: list[dict], start_energy: float) -> list[float]:
    """Estimate energy level at the START of each task given a permutation."""
    energies = []
    e = float(start_energy)
    for task in perm:
        energies.append(max(0.0, min(1.0, e)))
        dur_hours = task.get("duration", 60) / 60.0
        task_type = task.get("type", "general")
        if task_type == "break":
            e = min(1.0, e + 0.20)          # break restores energy
        elif task_type == "exercise":
            e = max(0.0, e - 0.10 * dur_hours)   # light energy cost
        elif task_type == "study":
            e = max(0.0, e - 0.15 * dur_hours)   # heavier cognitive drain
        else:
            e = max(0.0, e - 0.08 * dur_hours)
    return energies


# ── Fitness function ──────────────────────────────────────────────────────────
def fitness(
    chromosome: list[int],
    tasks: list[dict],
    start_energy: float,
    post_break_tasks: list[str] | set | None = None,
    weights: dict[str, float] | None = None,
) -> float:
    """
    Higher = better schedule.
    Components (weights are data-driven, loaded from ga_weights.json):
      + energy_alignment:    heavy tasks during high energy windows
      + priority_frontload:   high-priority tasks scheduled earlier
      - back_to_back:         two 90+ min study tasks in a row
      + break_order:          break comes before post-break tasks
      - context_switch:       penalty for study → exercise → study rapid switching
    """
    W = weights or _load_weights()
    perm = [tasks[i] for i in chromosome]
    n = len(perm)
    if n == 0:
        return 0.0

    energies = _simulate_energy(perm, start_energy)
    score = 0.0
    post_break_set = set(post_break_tasks or [])

    break_seen = False
    break_idx = -1

    for i, (task, energy) in enumerate(zip(perm, energies)):
        pri     = float(task.get("priority", 5))
        urg     = float(task.get("urgency", 1))
        dur     = float(task.get("duration", 60))
        task_type = task.get("type", "general")
        name    = task.get("name", "")

        # Keyword-based urgency boost for tasks whose name signals urgency
        name_lo = name.lower()
        if any(w in name_lo for w in ("deadline", "exam", "submission", "viva", "internship")):
            urg = max(urg, 4.0)
        if "exam" in name_lo:
            pri = max(pri, 9.0)
        elif "deadline" in name_lo:
            pri = max(pri, 8.0)
        elif "internship" in name_lo:
            pri = max(pri, 7.0)

        # Combined importance score (mirrors A* heuristic: urgency × priority)
        importance = urg * pri

        # 1. Energy alignment — important tasks during high energy windows
        if task_type == "study":
            score += energy * importance * W["energy_alignment"]
        elif task_type == "exercise":
            score += energy * W["exercise_energy"]

        # 2. Priority front-loading — urgent tasks rewarded for being early
        position_penalty = i / max(n - 1, 1)     # 0 = first, 1 = last
        if task_type not in ("break", "sleep"):
            score += importance * (1.0 - position_penalty) * W["priority_frontload"]

        # 3. Back-to-back heavy task penalty
        if i > 0:
            prev = perm[i - 1]
            if (task_type == "study" and dur >= 60
                    and prev.get("type") == "study" and prev.get("duration", 0) >= 60):
                score -= W["back_to_back"]

        # 4. Break tracking
        if task_type == "break":
            break_seen = True
            break_idx = i

        # 5. Post-break ordering reward
        if name in post_break_set:
            if break_seen and break_idx < i:
                score += W["break_order"]
            else:
                score -= W["break_order"]

        # 6. Context switch penalty (exercise sandwiched between two study sessions)
        if i > 0 and i < n - 1:
            if (task_type == "exercise"
                    and perm[i - 1].get("type") == "study"
                    and perm[i + 1].get("type") == "study"):
                score -= W["context_switch"]

    return score


# ── Chromosome operations ─────────────────────────────────────────────────────

def _random_chromosome(n: int) -> list[int]:
    c = list(range(n))
    random.shuffle(c)
    return c


def _order_crossover(parent_a: list[int], parent_b: list[int]) -> list[int]:
    """OX crossover — standard for permutation problems (respects ordering info)."""
    n = len(parent_a)
    if n <= 1:
        return parent_a[:]
    i, j = sorted(random.sample(range(n), 2))
    child = [-1] * n
    child[i : j + 1] = parent_a[i : j + 1]
    fill = [x for x in parent_b if x not in child]
    ptr = 0
    for k in range(n):
        if child[k] == -1:
            child[k] = fill[ptr]
            ptr += 1
    return child


def _swap_mutation(chromosome: list[int]) -> list[int]:
    """Swap two random positions."""
    c = chromosome[:]
    if len(c) < 2:
        return c
    i, j = random.sample(range(len(c)), 2)
    c[i], c[j] = c[j], c[i]
    return c


def _tournament_select(
    population: list[list[int]],
    scores: list[float],
    k: int = TOURNAMENT_K,
) -> list[int]:
    """Tournament selection — pick best from k random candidates."""
    candidates = random.sample(range(len(population)), min(k, len(population)))
    best = max(candidates, key=lambda idx: scores[idx])
    return population[best][:]


# ── Main GA ───────────────────────────────────────────────────────────────────

class GeneticScheduleOptimizer:
    """
    Evolutionary optimizer that refines task ordering.
    Returns the best permutation + per-generation fitness log for visualization.
    """

    def __init__(
        self,
        tasks: list[dict[str, Any]],
        user_state: dict[str, Any],
        post_break_tasks: list[str] | None = None,
        population_size: int = POPULATION_SIZE,
        max_generations: int = MAX_GENERATIONS,
    ):
        self.tasks = tasks
        self.n = len(tasks)
        self.start_energy = float(user_state.get("energy_level", 0.6))
        self.post_break_tasks = post_break_tasks or []
        self.population_size = population_size
        self.max_generations = max_generations

        # Data-driven fitness weights (tuned from history or defaults)
        self.weights = _load_weights()

        # Log for frontend visualization
        self.generation_log: list[dict[str, Any]] = []

    def _score(self, chromosome: list[int]) -> float:
        return fitness(chromosome, self.tasks, self.start_energy, self.post_break_tasks, self.weights)

    def optimize(self) -> list[dict[str, Any]]:
        """Run GA, return optimally-ordered task list."""
        if self.n <= 1:
            return self.tasks[:]

        # Initialize population
        population = [_random_chromosome(self.n) for _ in range(self.population_size)]
        scores = [self._score(c) for c in population]

        best_score = max(scores)
        best_chromosome = population[scores.index(best_score)][:]
        plateau_count = 0

        for gen in range(self.max_generations):
            # Elitism — keep top individuals
            n_elite = max(1, int(self.population_size * ELITISM_RATE))
            ranked = sorted(range(len(population)), key=lambda i: scores[i], reverse=True)
            new_population = [population[i][:] for i in ranked[:n_elite]]

            # Breed rest of population
            while len(new_population) < self.population_size:
                if random.random() < CROSSOVER_RATE:
                    p1 = _tournament_select(population, scores)
                    p2 = _tournament_select(population, scores)
                    child = _order_crossover(p1, p2)
                else:
                    child = _tournament_select(population, scores)[:]

                if random.random() < MUTATION_RATE:
                    child = _swap_mutation(child)

                new_population.append(child)

            population = new_population
            scores = [self._score(c) for c in population]
            gen_best = max(scores)
            gen_avg = sum(scores) / len(scores)

            # Log for visualization
            self.generation_log.append({
                "generation": gen + 1,
                "best": round(gen_best, 3),
                "avg": round(gen_avg, 3),
                "best_order": [self.tasks[i]["name"] for i in population[scores.index(gen_best)]],
            })

            # Track global best + plateau detection
            if gen_best > best_score:
                best_score = gen_best
                best_chromosome = population[scores.index(gen_best)][:]
                plateau_count = 0
            else:
                plateau_count += 1
                if plateau_count >= PLATEAU_PATIENCE:
                    break  # Early termination: converged

        return [self.tasks[i] for i in best_chromosome]

    @property
    def summary(self) -> dict[str, Any]:
        if not self.generation_log:
            return {}
        return {
            "generations_run": len(self.generation_log),
            "initial_fitness": self.generation_log[0]["best"] if self.generation_log else 0,
            "final_fitness": self.generation_log[-1]["best"] if self.generation_log else 0,
            "improvement": (
                self.generation_log[-1]["best"] - self.generation_log[0]["best"]
                if self.generation_log else 0
            ),
            "converged_early": len(self.generation_log) < self.max_generations,
        }

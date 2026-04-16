# AI Life OS — Master Development Prompt for Claude Opus
> **Abhinav Teja · SRM University AP · B.Tech CSE (AI & ML)**  
> Full-stack Intelligent Personal Productivity Assistant — built from AI first principles.

---

## 🧠 WHO YOU ARE & WHAT YOU ARE BUILDING

You are a senior AI systems engineer helping build **AI Life OS** — an Intelligent Personal Productivity Assistant that takes a single natural language input from a student and produces an optimized, constraint-aware daily schedule using **six AI modules** rooted in classical AI theory.

This is **NOT a chatbot**. This is **NOT a GPT wrapper**. Every decision this system makes is computed using:
- Rule-based forward chaining (Experta)
- Constraint satisfaction (python-constraint)
- A* heuristic search (NetworkX + heapq)
- STRIPS-style planning (NetworkX DAG)
- Supervised learning + optional RL (scikit-learn + gymnasium)

The entire codebase must be **production-quality, well-commented, and academically defensible** — each module must map clearly to its AI syllabus unit so the student can explain every line during a viva.

---

## 📁 REPOSITORY STRUCTURE

Build this exact folder structure. Do not deviate.

```
ai-life-os/
├── backend/
│   ├── main.py                   # FastAPI entrypoint
│   ├── config.py                 # All constants, thresholds, settings
│   ├── models.py                 # Pydantic request/response models
│   ├── pipeline.py               # Orchestrates M1 → M2 → M3 → M4 → M5
│   │
│   ├── modules/
│   │   ├── m1_nlp/
│   │   │   ├── __init__.py
│   │   │   ├── intent_detector.py        # sentence-transformers intent
│   │   │   ├── sentiment_analyzer.py     # spaCy + rule-based sentiment
│   │   │   └── entity_extractor.py       # spaCy NER + regex
│   │   │
│   │   ├── m2_decision/
│   │   │   ├── __init__.py
│   │   │   ├── rule_engine.py            # Experta forward chaining rules
│   │   │   └── knowledge_base.py         # FOL predicate store
│   │   │
│   │   ├── m3_memory/
│   │   │   ├── __init__.py
│   │   │   ├── memory_store.py           # SQLite CRUD for FOL facts
│   │   │   └── fol_predicates.py         # Predicate definitions
│   │   │
│   │   ├── m4_search_csp/
│   │   │   ├── __init__.py
│   │   │   ├── csp_scheduler.py          # python-constraint CSP solver
│   │   │   ├── astar_search.py           # A* over task state space
│   │   │   └── heuristics.py             # Priority heuristic functions
│   │   │
│   │   ├── m5_planner/
│   │   │   ├── __init__.py
│   │   │   ├── planner_agent.py          # STRIPS decomposition + DAG
│   │   │   └── goal_decomposer.py        # Goal → subtask breakdown
│   │   │
│   │   └── m6_learning/
│   │       ├── __init__.py
│   │       ├── behavior_tracker.py       # Records completions/skips
│   │       ├── pattern_learner.py        # scikit-learn model
│   │       └── rl_agent.py               # Optional RL reward loop
│   │
│   ├── database/
│   │   ├── db.py                         # SQLAlchemy setup
│   │   ├── migrations/                   # Alembic migrations
│   │   └── schemas.sql                   # Raw schema for reference
│   │
│   └── tests/
│       ├── test_m1_nlp.py
│       ├── test_m2_decision.py
│       ├── test_m4_csp.py
│       └── test_pipeline.py
│
├── frontend/
│   ├── src/
│   │   ├── App.tsx
│   │   ├── components/
│   │   │   ├── InputPanel.tsx            # User text input
│   │   │   ├── ScheduleTimeline.tsx      # Visual schedule output
│   │   │   ├── AIExplanation.tsx         # Why AI made each decision
│   │   │   ├── MoodIndicator.tsx         # Detected sentiment display
│   │   │   └── ModuleStatus.tsx          # Which modules fired
│   │   ├── hooks/
│   │   │   └── useSchedule.ts
│   │   └── api/
│   │       └── client.ts                 # Axios API calls
│   ├── package.json
│   └── vite.config.ts
│
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.frontend
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🔬 MODULE-BY-MODULE SPECIFICATION

### M1 · NLP ENGINE
**Syllabus Unit:** Unit 1 — Machine Learning + Deep Learning  
**Purpose:** Parse raw user text into structured JSON consumed by all downstream modules.

#### What it must do:
1. **Intent Detection** — classify the user's primary intent into one of: `study`, `rest`, `exercise`, `work`, `social`, `mixed`
2. **Sentiment Analysis** — detect energy/mood: `tired`, `stressed`, `motivated`, `neutral`, `overwhelmed`
3. **Named Entity Extraction** — extract: tasks, deadlines, durations, locations, priority signals

#### How to build it:

**Intent Detection — `intent_detector.py`**
```python
# Use sentence-transformers all-MiniLM-L6-v2
# Zero-shot: embed user input, compute cosine similarity against
# prototype sentences for each intent class.
# NO fine-tuning needed. NO labeled dataset needed.

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np

INTENT_PROTOTYPES = {
    "study": [
        "I have an exam tomorrow",
        "I need to study and revise",
        "I have assignments to complete",
        "I need to prepare for a test"
    ],
    "rest": [
        "I am very tired and exhausted",
        "I need to sleep and recover",
        "I feel drained and need rest"
    ],
    "exercise": [
        "I have gym planned",
        "I want to work out today",
        "I have a run scheduled"
    ],
    "work": [
        "I have a project deadline",
        "I need to finish my internship task",
        "I have a meeting and work tasks"
    ],
    "mixed": [
        "I have both study and gym today",
        "I need to balance multiple activities"
    ]
}

class IntentDetector:
    def __init__(self):
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        # Pre-embed all prototypes once at startup
        self.prototype_embeddings = {}
        for intent, sentences in INTENT_PROTOTYPES.items():
            self.prototype_embeddings[intent] = self.model.encode(sentences)
    
    def detect(self, text: str) -> dict:
        user_embedding = self.model.encode([text])
        scores = {}
        for intent, proto_embs in self.prototype_embeddings.items():
            sims = cosine_similarity(user_embedding, proto_embs)
            scores[intent] = float(np.max(sims))
        best_intent = max(scores, key=scores.get)
        return {
            "intent": best_intent,
            "confidence": scores[best_intent],
            "all_scores": scores
        }
```

**Sentiment Analysis — `sentiment_analyzer.py`**
```python
# Use spaCy for tokenization + custom rule-based sentiment
# Map adjectives and keywords to energy levels (0.0 to 1.0)

SENTIMENT_KEYWORDS = {
    "tired": ["tired", "exhausted", "sleepy", "drained", "fatigued"],
    "stressed": ["stressed", "anxious", "worried", "nervous", "overwhelmed"],
    "motivated": ["motivated", "energetic", "ready", "pumped", "focused"],
    "neutral": [],
}

# Also extract energy_level as float 0.0-1.0
# tired=0.2, stressed=0.4, neutral=0.6, motivated=0.9
```

**Entity Extraction — `entity_extractor.py`**
```python
# Use spaCy en_core_web_sm for base NER
# Add custom regex patterns for:
# - Time expressions: "3 PM", "tomorrow", "in 2 hours"
# - Duration: "60 minutes", "2 hours"  
# - Task names: nouns after "have", "need to", "plan to"
# - Priority signals: "important", "urgent", "must"

# Output format:
{
    "tasks": ["exam revision", "gym", "assignment"],
    "deadlines": ["tomorrow", "3 PM"],
    "durations": {"exam revision": 120, "gym": 60},
    "priority_signals": ["exam"],
    "raw_entities": [...]  # spaCy ents
}
```

**Unified Output from M1:**
```json
{
    "intent": "study",
    "confidence": 0.91,
    "sentiment": "tired",
    "energy_level": 0.2,
    "entities": {
        "tasks": ["exam revision", "gym"],
        "deadlines": ["tomorrow"],
        "durations": {"exam revision": 120, "gym": 60},
        "priority_signals": ["exam"]
    },
    "raw_text": "I am tired and have an exam tomorrow and gym planned"
}
```

---

### M2 · DECISION ENGINE
**Syllabus Unit:** Unit 3 — Knowledge Representation, Logic & Reasoning  
**Purpose:** Apply forward-chaining rules over FOL-style facts to make intelligent decisions about task priority, workload reduction, and constraint flags.

#### How to build it:

**Rule Engine — `rule_engine.py`**
```python
# Use Experta (pip install experta)
# Experta is Python CLIPS — it does forward chaining over a Working Memory
# Each rule: IF conditions on facts → THEN assert new facts / modify priorities

from experta import *

class UserState(Fact):
    """Represents the current user state facts"""
    pass

class Task(Fact):
    """Represents a task with name, priority, duration, deadline"""
    pass

class Decision(Fact):
    """Output decisions asserted by rules"""
    pass

class LifeOSRules(KnowledgeEngine):

    @Rule(UserState(sentiment='tired'),
          Task(name=MATCH.task, deadline='tomorrow'))
    def tired_with_upcoming_deadline(self, task):
        """FOL equivalent: tired(user) ∧ deadline_tomorrow(task) → raise_priority(task) ∧ reduce_workload"""
        self.declare(Decision(
            action='raise_priority',
            target=task,
            reason='User is tired but has deadline tomorrow — maximize exam focus'
        ))
        self.declare(Decision(
            action='reduce_total_hours',
            value=5,
            reason='Tired state: cap work at 5 hours'
        ))

    @Rule(UserState(energy_level=L(0.3)),  # energy < 30%
          salience=10)
    def low_energy_mandatory_break(self):
        """FOL: energy_low(user) → insert_break(mandatory=True)"""
        self.declare(Decision(
            action='insert_break',
            duration=20,
            mandatory=True,
            reason='Energy below 30% — mandatory 20-min break required'
        ))

    @Rule(UserState(sentiment='tired'),
          Task(name='gym'))
    def tired_gym_optional(self):
        """FOL: tired(user) ∧ planned(gym) → set_optional(gym)"""
        self.declare(Decision(
            action='set_optional',
            target='gym',
            reason='User is tired — gym demoted to optional, not removed'
        ))

    @Rule(Task(total_hours=P(lambda h: h > 6)))
    def overloaded_trigger_csp(self):
        """FOL: total_workload > 6hrs → trigger_csp_solver"""
        self.declare(Decision(
            action='trigger_csp',
            reason='Task load exceeds 6 hours — CSP needed to fit within day'
        ))

    @Rule(UserState(sentiment='stressed'),
          Task(count=P(lambda c: c > 4)))
    def stressed_reduce_tasks(self):
        """FOL: stressed(user) ∧ task_count > 4 → limit_tasks(4)"""
        self.declare(Decision(
            action='limit_task_count',
            value=4,
            reason='Stressed with many tasks — limit to 4 most critical'
        ))
```

**Knowledge Base — `knowledge_base.py`**
```python
# Stores FOL predicates as Python dataclass records in SQLite
# Predicate form: predicate_name(subject, object, value, timestamp)

# Examples of stored predicates:
# tired(user_001, True, 2024-01-15T09:00)
# exam_near(user_001, "ML_exam", "2024-01-16", 2024-01-15T09:00)
# gym_planned(user_001, "gym", True, 2024-01-15T09:00)
# energy_level(user_001, 0.2, 2024-01-15T09:00)

# These are loaded into Experta's Working Memory at session start
# and updated after each decision cycle
```

---

### M3 · MEMORY SYSTEM
**Syllabus Unit:** Unit 3 (continued) + Unit 5  
**Purpose:** Persist user state, FOL facts, and behavior history across sessions.

#### Database Schema:
```sql
-- SQLite schema (migrate to PostgreSQL for production)

CREATE TABLE users (
    id TEXT PRIMARY KEY,
    name TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE fol_facts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    predicate TEXT,          -- e.g., "tired", "exam_near"
    subject TEXT,            -- e.g., "user_001"
    object TEXT,             -- e.g., "ML_exam"
    value TEXT,              -- e.g., "True", "0.2"
    session_id TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(id)
);

CREATE TABLE behavior_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    task_name TEXT,
    mood_at_time TEXT,
    energy_at_time REAL,
    scheduled_duration INTEGER,
    actual_duration INTEGER,
    outcome TEXT,            -- "completed", "skipped", "rescheduled"
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE schedules (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id TEXT,
    session_id TEXT,
    input_text TEXT,
    schedule_json TEXT,      -- Full schedule as JSON
    decisions_json TEXT,     -- All rule decisions fired
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
```

---

### M4 · CSP SCHEDULER + A* SEARCH
**Syllabus Unit:** Unit 2 — Search + CSP  
**Purpose:** Takes the list of tasks + decisions from M2 and produces an optimally ordered, constraint-satisfying schedule.

#### CSP Scheduler — `csp_scheduler.py`
```python
# Use python-constraint library
# Variables: each task = a variable
# Domain: possible time slots (30-min blocks from 6 AM to 11 PM)
# Constraints:
#   Hard: total_work_hours ≤ 5 (if tired), sleep_start ≥ 11 PM
#   Hard: no two tasks overlap
#   Soft: high-priority tasks in morning (when energy is highest)
#   Soft: gym only if energy > 0.4

from constraint import Problem, AllDifferentConstraint

class CSPScheduler:
    def __init__(self, tasks, user_state, decisions):
        self.tasks = tasks          # List of task dicts
        self.user_state = user_state
        self.decisions = decisions  # From M2 rule engine
        self.problem = Problem()
    
    def build_time_slots(self):
        # Generate 30-min slots from 6:00 AM to 10:30 PM = 34 slots
        slots = []
        for hour in range(6, 23):
            slots.append(f"{hour:02d}:00")
            slots.append(f"{hour:02d}:30")
        return slots
    
    def add_constraints(self):
        slots = self.build_time_slots()
        
        # Add each task as a CSP variable
        for task in self.tasks:
            if task.get('optional') and self.user_state['energy_level'] < 0.4:
                continue  # Skip optional tasks under low energy
            self.problem.addVariable(task['name'], slots)
        
        # Hard constraint: no two tasks at same time slot
        self.problem.addConstraint(AllDifferentConstraint())
        
        # Hard constraint: study tasks before 9 PM
        def study_before_9pm(slot):
            hour = int(slot.split(':')[0])
            return hour < 21
        
        for task in self.tasks:
            if task.get('type') == 'study':
                self.problem.addConstraint(study_before_9pm, [task['name']])
        
        # Hard constraint: sleep block must start by 11 PM
        # (enforced by limiting available slots to before 23:00)
    
    def solve(self):
        solution = self.problem.getSolution()
        if not solution:
            # Fallback: greedy assignment by priority order
            return self._greedy_fallback()
        return self._format_solution(solution)
    
    def _greedy_fallback(self):
        # Sort by priority score, assign sequentially
        sorted_tasks = sorted(self.tasks, 
                              key=lambda t: t.get('priority', 5), 
                              reverse=True)
        schedule = []
        current_time = 8 * 60  # 8 AM in minutes
        for task in sorted_tasks:
            schedule.append({
                "task": task['name'],
                "start": self._mins_to_time(current_time),
                "duration": task.get('duration', 60),
                "priority": task.get('priority', 5)
            })
            current_time += task.get('duration', 60) + 15  # 15-min buffer
        return schedule
```

#### A* Search — `astar_search.py`
```python
# Model task ordering as a state-space search problem
# State: (tasks_remaining, tasks_scheduled, current_time, current_energy)
# Goal: tasks_remaining is empty, all hard constraints satisfied
# Heuristic: h(n) = sum of (priority × urgency) for remaining tasks

import heapq
import networkx as nx

class AStarTaskSearch:
    def __init__(self, tasks, user_state):
        self.tasks = tasks
        self.user_state = user_state
        self.graph = nx.DiGraph()
    
    def heuristic(self, remaining_tasks, current_energy):
        """
        h(n) = sum of priority_scores for remaining tasks
        Higher priority remaining = worse state (more to do)
        Adjusted by energy: tired user penalized for high-load states
        """
        total = sum(
            t.get('urgency', 1) * t.get('priority', 1)
            for t in remaining_tasks
        )
        energy_penalty = (1 - current_energy) * len(remaining_tasks) * 0.5
        return total + energy_penalty
    
    def cost(self, task, current_energy):
        """
        g(n) = actual cost to schedule this task
        Cost = duration * (1/priority) * energy_adjustment
        """
        priority = task.get('priority', 5)
        duration = task.get('duration', 60)
        return (duration / priority) * (1 + (1 - current_energy))
    
    def search(self):
        initial_state = (
            tuple(t['name'] for t in self.tasks),  # remaining
            (),                                      # scheduled
            8 * 60,                                  # start at 8 AM (minutes)
            self.user_state['energy_level']
        )
        
        # Priority queue: (f_score, state)
        open_set = [(0, initial_state)]
        came_from = {}
        g_scores = {initial_state: 0}
        
        while open_set:
            _, current = heapq.heappop(open_set)
            remaining, scheduled, time, energy = current
            
            if not remaining:  # Goal reached
                return self._reconstruct_path(scheduled)
            
            for task_name in remaining:
                task = next(t for t in self.tasks if t['name'] == task_name)
                new_remaining = tuple(t for t in remaining if t != task_name)
                new_scheduled = scheduled + (task_name,)
                new_time = time + task.get('duration', 60) + 15
                # Energy decreases with work, increases slightly after break
                new_energy = max(0, energy - 0.05 * (task.get('duration', 60) / 60))
                
                new_state = (new_remaining, new_scheduled, new_time, new_energy)
                tentative_g = g_scores[current] + self.cost(task, energy)
                
                if new_state not in g_scores or tentative_g < g_scores[new_state]:
                    g_scores[new_state] = tentative_g
                    h = self.heuristic(
                        [t for t in self.tasks if t['name'] in new_remaining],
                        new_energy
                    )
                    f = tentative_g + h
                    heapq.heappush(open_set, (f, new_state))
                    came_from[new_state] = current
        
        return []  # No solution found
```

---

### M5 · PLANNER AGENT
**Syllabus Unit:** Unit 4 — Planning (STRIPS)  
**Purpose:** Decomposes high-level goals into concrete subtasks using STRIPS-style representation, building a Directed Acyclic Graph of the execution plan.

#### How to build it:

**STRIPS Representation:**
```python
# Each task has:
# - Preconditions: what must be true before this task can start
# - Effects: what becomes true after this task completes
# - Actions: concrete steps

TASK_LIBRARY = {
    "exam_revision": {
        "preconditions": ["materials_available", "focus_possible"],
        "effects": ["exam_prepared", "energy_reduced"],
        "subtasks": ["gather_notes", "read_chapter", "practice_mcq", "review_mistakes"],
        "duration_per_subtask": 30,  # minutes
    },
    "gym": {
        "preconditions": ["energy_sufficient", "time_available"],
        "effects": ["fitness_maintained", "energy_increased_later"],
        "subtasks": ["warmup", "main_workout", "cooldown"],
        "duration_per_subtask": 20,
    },
    "break": {
        "preconditions": [],
        "effects": ["energy_restored"],
        "subtasks": ["rest"],
        "duration_per_subtask": 20,
    }
}

# Planner checks preconditions, applies effects, builds DAG
# If precondition not met → insert prerequisite task first
```

**DAG Construction — `planner_agent.py`**
```python
import networkx as nx

class PlannerAgent:
    def __init__(self, goals, user_state, decisions):
        self.goals = goals           # High-level goals from M2
        self.user_state = user_state
        self.decisions = decisions
        self.dag = nx.DiGraph()
        self.world_state = set()     # Current true facts
        
        # Initialize world state from user input
        if user_state['energy_level'] > 0.5:
            self.world_state.add('energy_sufficient')
        self.world_state.add('materials_available')  # Assume default
    
    def decompose_goal(self, goal_name):
        """
        STRIPS decomposition:
        1. Check if goal's preconditions are met
        2. If not, recursively add precondition-satisfying tasks
        3. Add goal's subtasks to DAG with ordering edges
        4. Apply goal's effects to world state
        """
        task_def = TASK_LIBRARY.get(goal_name, {})
        preconditions = task_def.get('preconditions', [])
        
        # Check preconditions
        for precond in preconditions:
            if precond not in self.world_state:
                # Insert a task that establishes this precondition
                satisfying_task = self._find_satisfying_task(precond)
                if satisfying_task:
                    self.decompose_goal(satisfying_task)
        
        # Add subtasks to DAG
        subtasks = task_def.get('subtasks', [goal_name])
        prev = None
        for subtask in subtasks:
            node_id = f"{goal_name}_{subtask}"
            self.dag.add_node(node_id, 
                              label=subtask, 
                              parent_goal=goal_name,
                              duration=task_def.get('duration_per_subtask', 30))
            if prev:
                self.dag.add_edge(prev, node_id)  # Sequential ordering
            prev = node_id
        
        # Apply effects
        for effect in task_def.get('effects', []):
            self.world_state.add(effect)
    
    def build_plan(self):
        """Build complete plan DAG for all goals"""
        for goal in self.goals:
            self.decompose_goal(goal)
        
        # Topological sort = execution order
        execution_order = list(nx.topological_sort(self.dag))
        return self._format_plan(execution_order)
    
    def _format_plan(self, execution_order):
        plan = []
        for node in execution_order:
            data = self.dag.nodes[node]
            plan.append({
                "step": node,
                "label": data.get('label', node),
                "goal": data.get('parent_goal'),
                "duration": data.get('duration', 30)
            })
        return plan
```

---

### M6 · LEARNING SYSTEM
**Syllabus Unit:** Unit 5 — Machine Learning + RL  
**Purpose:** Learn from past behavior to personalize future schedules.

#### Pattern Learner — `pattern_learner.py`
```python
# Use scikit-learn RandomForestClassifier
# Features: mood, energy_level, time_of_day, task_type, day_of_week
# Target: completion_outcome ("completed", "skipped", "rescheduled")

from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import pandas as pd
import sqlite3

class PatternLearner:
    def __init__(self, db_path):
        self.db_path = db_path
        self.model = RandomForestClassifier(n_estimators=50, random_state=42)
        self.trained = False
    
    def load_data(self, user_id):
        conn = sqlite3.connect(self.db_path)
        df = pd.read_sql(
            "SELECT * FROM behavior_history WHERE user_id = ?",
            conn, params=[user_id]
        )
        conn.close()
        return df
    
    def train(self, user_id):
        df = self.load_data(user_id)
        if len(df) < 10:  # Need minimum history
            return False
        
        # Feature engineering
        le = LabelEncoder()
        df['mood_encoded'] = le.fit_transform(df['mood_at_time'])
        df['task_encoded'] = le.fit_transform(df['task_name'])
        
        X = df[['mood_encoded', 'energy_at_time', 'task_encoded', 'scheduled_duration']]
        y = df['outcome']
        
        self.model.fit(X, y)
        self.trained = True
        return True
    
    def predict_completion(self, task, user_state):
        """Predict if user will complete this task given current state"""
        if not self.trained:
            return {"prediction": "unknown", "confidence": 0}
        
        features = [[
            self._encode_mood(user_state['sentiment']),
            user_state['energy_level'],
            self._encode_task(task['name']),
            task['duration']
        ]]
        prediction = self.model.predict(features)[0]
        confidence = max(self.model.predict_proba(features)[0])
        return {"prediction": prediction, "confidence": confidence}
    
    def adjust_schedule_weights(self, tasks, user_state):
        """
        Use learned patterns to boost/reduce task priorities.
        If model predicts 'skipped' for a task, reduce its slot
        or suggest a better time.
        """
        adjusted = []
        for task in tasks:
            pred = self.predict_completion(task, user_state)
            task['completion_probability'] = pred.get('confidence', 0.5)
            if pred.get('prediction') == 'skipped':
                task['schedule_note'] = 'Historically skipped in this mood — consider reducing duration'
            adjusted.append(task)
        return adjusted
```

#### Optional RL Agent — `rl_agent.py`
```python
# Simple Q-learning reward loop (bonus marks)
# State: (mood, energy_level, tasks_remaining_count)
# Actions: (schedule_as_is, reduce_workload, add_break, reorder_tasks)
# Reward: +1 for each completed task, -0.5 for each skipped task

# This is intentionally simple for demo purposes.
# Key: show you understand state/action/reward/Q-table structure.

import numpy as np

class ScheduleRLAgent:
    def __init__(self):
        # Q-table: states × actions
        self.q_table = {}
        self.alpha = 0.1   # Learning rate
        self.gamma = 0.9   # Discount factor
        self.epsilon = 0.1 # Exploration rate
        
        self.actions = [
            'schedule_as_is',
            'reduce_workload',
            'add_mandatory_break',
            'reorder_by_priority'
        ]
    
    def discretize_state(self, user_state, task_count):
        """Convert continuous state to discrete for Q-table"""
        mood_map = {'tired': 0, 'stressed': 1, 'neutral': 2, 'motivated': 3}
        energy_bucket = int(user_state['energy_level'] * 3)  # 0,1,2,3
        mood_val = mood_map.get(user_state['sentiment'], 2)
        task_bucket = min(task_count // 2, 4)  # 0-4
        return (mood_val, energy_bucket, task_bucket)
    
    def choose_action(self, state):
        if np.random.random() < self.epsilon:
            return np.random.choice(self.actions)
        if state not in self.q_table:
            return 'schedule_as_is'
        return self.actions[np.argmax(self.q_table[state])]
    
    def update(self, state, action, reward, next_state):
        if state not in self.q_table:
            self.q_table[state] = np.zeros(len(self.actions))
        action_idx = self.actions.index(action)
        next_max = np.max(self.q_table.get(next_state, np.zeros(len(self.actions))))
        self.q_table[state][action_idx] += self.alpha * (
            reward + self.gamma * next_max - self.q_table[state][action_idx]
        )
```

---

## 🔁 PIPELINE ORCHESTRATION

**`pipeline.py`** — This is the heart of the system. It calls each module in order and passes structured data between them.

```python
# pipeline.py
async def run_pipeline(user_input: str, user_id: str, session_id: str) -> dict:
    """
    Full AI Life OS pipeline:
    Input text → M1 NLP → M2 Decision → M4 CSP+A* → M5 Planner → M6 Learning → Output
    """
    
    # ── STEP 1: NLP Engine (M1) ──────────────────────────────────────
    nlp_result = nlp_engine.parse(user_input)
    # Returns: intent, sentiment, energy_level, entities
    
    # ── STEP 2: Load memory from DB (M3) ─────────────────────────────
    history = memory_store.load_user_history(user_id)
    fol_facts = memory_store.load_fol_facts(user_id)
    
    # ── STEP 3: Decision Engine (M2) ─────────────────────────────────
    tasks = build_task_list(nlp_result)  # Convert entities to Task objects
    decisions = rule_engine.run(nlp_result, tasks, fol_facts)
    # Returns: list of Decision objects (raise_priority, set_optional, etc.)
    
    # Apply decisions to tasks
    tasks = apply_decisions(tasks, decisions)
    
    # ── STEP 4: Learning adjustment (M6) ─────────────────────────────
    if pattern_learner.trained:
        tasks = pattern_learner.adjust_schedule_weights(tasks, nlp_result)
    
    # ── STEP 5: A* Search for optimal ordering (M4) ──────────────────
    astar = AStarTaskSearch(tasks, nlp_result)
    ordered_tasks = astar.search()
    
    # ── STEP 6: CSP Scheduling for time assignment (M4) ──────────────
    scheduler = CSPScheduler(ordered_tasks, nlp_result, decisions)
    scheduler.add_constraints()
    scheduled_slots = scheduler.solve()
    
    # ── STEP 7: STRIPS Planning / DAG (M5) ───────────────────────────
    goals = [t['name'] for t in ordered_tasks]
    planner = PlannerAgent(goals, nlp_result, decisions)
    detailed_plan = planner.build_plan()
    
    # ── STEP 8: Persist to memory (M3) ───────────────────────────────
    memory_store.save_fol_facts(user_id, session_id, nlp_result)
    memory_store.save_schedule(user_id, session_id, user_input, scheduled_slots)
    
    # ── STEP 9: Build final output ────────────────────────────────────
    return {
        "schedule": scheduled_slots,
        "detailed_plan": detailed_plan,
        "decisions": [d.as_dict() for d in decisions],
        "nlp_analysis": nlp_result,
        "explanation": generate_explanation(decisions, scheduled_slots),
        "session_id": session_id
    }
```

---

## 🌐 API SPECIFICATION

**FastAPI — `main.py`**

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="AI Life OS", version="2.0")

app.add_middleware(CORSMiddleware, allow_origins=["*"])

@app.post("/api/schedule")
async def create_schedule(request: ScheduleRequest):
    """
    Main endpoint. Takes user input, returns full schedule.
    Input: { "text": "I am tired, exam tomorrow, gym planned", "user_id": "abc123" }
    Output: { schedule, decisions, nlp_analysis, explanation }
    """

@app.post("/api/feedback")
async def submit_feedback(feedback: FeedbackRequest):
    """
    User reports what they actually completed.
    Used by M6 learning system.
    Input: { "session_id": "...", "task_name": "...", "outcome": "completed" }
    """

@app.get("/api/history/{user_id}")
async def get_history(user_id: str):
    """Returns past schedules and completion patterns"""

@app.get("/api/explain/{session_id}")
async def get_explanation(session_id: str):
    """Returns why each decision was made — maps to specific rules"""

@app.get("/health")
async def health():
    return {"status": "ok", "modules": ["nlp", "decision", "csp", "planner", "learning"]}
```

---

## 🖥️ FRONTEND SPECIFICATION

**Tech:** React + Vite + TypeScript + TailwindCSS

### Components to build:

**`InputPanel.tsx`**
- Large textarea for user to type natural language input
- Submit button labeled "Plan My Day"
- Character counter
- Example prompts (clickable): "I'm tired, exam tomorrow, gym planned"

**`AIExplanation.tsx`**
- Shows which rules fired and why
- Example: "🧠 Rule fired: tired ∧ exam_near → gym set optional"
- Color-coded by module (M1=blue, M2=orange, M4=green, M5=purple)

**`ScheduleTimeline.tsx`**
- Visual horizontal timeline (6 AM → 11 PM)
- Color-coded task blocks (study=blue, break=green, gym=orange, sleep=gray)
- Each block shows: task name, time, duration, priority badge
- Click on block → shows subtasks from STRIPS planner

**`MoodIndicator.tsx`**
- Shows detected intent and sentiment
- Energy bar (0-100%)
- "AI detected: Tired · Study Intent · Exam Priority"

**`ModuleStatus.tsx`**
- Shows which of the 6 modules ran
- Each module: name, status (✓ ran / ○ skipped), key output

### API Call:
```typescript
// api/client.ts
const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export async function createSchedule(text: string, userId: string) {
  const res = await fetch(`${API_BASE}/api/schedule`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text, user_id: userId })
  });
  if (!res.ok) throw new Error('Schedule creation failed');
  return res.json();
}
```

---

## 📦 DEPENDENCIES

**`requirements.txt`**
```
# Core
fastapi==0.111.0
uvicorn[standard]==0.30.0
pydantic==2.7.0
python-dotenv==1.0.1

# NLP — M1
sentence-transformers==3.0.0
spacy==3.7.4
# After install: python -m spacy download en_core_web_sm

# Rule Engine — M2
experta==1.9.4

# Search + CSP — M4
python-constraint==1.4.2
networkx==3.3
numpy==1.26.4

# Learning — M6
scikit-learn==1.5.0
pandas==2.2.2
gymnasium==0.29.1  # For RL (bonus)

# Database — M3
sqlalchemy==2.0.30
alembic==1.13.1

# Dev
pytest==8.2.0
httpx==0.27.0  # For FastAPI test client
```

**`package.json` (frontend)**
```json
{
  "dependencies": {
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "axios": "^1.7.0",
    "tailwindcss": "^3.4.0"
  },
  "devDependencies": {
    "typescript": "^5.4.0",
    "@vitejs/plugin-react": "^4.3.0",
    "vite": "^5.2.0"
  }
}
```

---

## 🐳 DOCKER SETUP

**`docker-compose.yml`**
```yaml
version: '3.9'

services:
  backend:
    build:
      context: .
      dockerfile: Dockerfile.backend
    ports:
      - "8000:8000"
    environment:
      - DATABASE_URL=sqlite:///./ailifeos.db
    volumes:
      - ./backend:/app
      - sqlite_data:/app/data

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile.frontend
    ports:
      - "3000:3000"
    environment:
      - VITE_API_URL=http://localhost:8000
    depends_on:
      - backend

volumes:
  sqlite_data:
```

**`Dockerfile.backend`**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN python -m spacy download en_core_web_sm
COPY backend/ .
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
```

---

## 🗓️ BUILD ORDER (Week-by-Week)

### Phase 1 · Week 1–2: Foundation
**Goal: M1 + M2 working end-to-end with basic API**

```
Day 1-2:  Set up repo structure, Docker, FastAPI skeleton, SQLite schema
Day 3-4:  Build M1 — intent_detector.py + entity_extractor.py
          Test: assert detect("I am tired, exam tomorrow")["intent"] == "study"
Day 5-6:  Build M2 — Experta rules + knowledge_base.py
          Test: assert "raise_priority" in [d.action for d in decisions]
Day 7:    Wire M1 → M2 in pipeline.py, test /api/schedule endpoint
Day 8-9:  Build M3 — memory_store.py, SQLite CRUD
Day 10:   Integration test: full M1+M2+M3 pipeline
```

### Phase 2 · Week 2–3: Intelligence
**Goal: CSP + A* + Planner producing real schedules**

```
Day 11-12: Build M4 — csp_scheduler.py + constraints
           Test: schedule fits within day, no overlaps
Day 13-14: Build M4 — astar_search.py + heuristics
           Test: A* produces task order by priority
Day 15-16: Build M5 — planner_agent.py + STRIPS decomposition
           Test: "exam_revision" decomposes into 4 subtasks in correct order
Day 17:    Full pipeline integration test with all 5 modules
Day 18-19: Build React frontend — InputPanel + ScheduleTimeline
Day 20:    End-to-end: type in browser, see schedule rendered
```

### Phase 3 · Week 4: Polish + Bonus
**Goal: Learning module, UI polish, demo readiness**

```
Day 21-22: Build M6 — behavior_tracker.py + pattern_learner.py
Day 23:    Optional RL agent (Minimax for bonus marks)
Day 24:    UI polish — AIExplanation, MoodIndicator, ModuleStatus
Day 25:    Demo script: 3 different test inputs with expected outputs
Day 26:    Write report sections mapping each module to syllabus unit
Day 27-28: Bug fixes, edge cases, viva prep
```

---

## 🎯 THREE DEMO SCENARIOS

Build and test these exact scenarios. They will be used in the viva.

**Scenario 1 — Tired + High Stakes**
```
Input:  "I am very tired and have a machine learning exam tomorrow and I had planned gym"
Expected:
  - Intent: study | Sentiment: tired | Energy: 0.2
  - Rules fired: tired∧exam_near→raise_priority, tired∧gym→set_optional
  - Schedule: [08:00 Revision 90min] [09:45 MCQ Practice 60min] [10:50 Break 20min] 
              [11:15 Revision 60min] [gym: OPTIONAL 17:00] [23:00 Sleep]
  - Gym marked optional, exam tasks in morning slots
```

**Scenario 2 — Motivated + Many Tasks**
```
Input:  "I'm feeling great today! I have 3 assignments, gym, and want to read a book"
Expected:
  - Intent: mixed | Sentiment: motivated | Energy: 0.9
  - No workload reduction. All tasks scheduled.
  - Assignments ordered by deadline priority via A*
  - Gym scheduled in late afternoon (not optional)
```

**Scenario 3 — Stressed + Overloaded**
```
Input:  "I'm so stressed. I have 5 deadlines this week, an internship task, and my parents are visiting"
Expected:
  - Intent: work | Sentiment: stressed | Energy: 0.4
  - Rule: stressed∧task_count>4→limit_tasks(4)
  - Only top 4 tasks by urgency scheduled
  - Mandatory break inserted
  - "Social" (parents) task gets an evening slot
```

---

## 🎤 VIVA PREPARATION — KEY QUESTIONS

Be ready to answer these:

**On M1 (NLP):**
> "Why sentence-transformers over DistilBERT?"  
> Answer: Zero-shot — no labeled training data needed. Faster at inference. Still demonstrates transformer embeddings from Unit 1. `all-MiniLM-L6-v2` is specifically optimized for semantic similarity, which is exactly what intent matching needs.

**On M2 (Rules):**
> "Is Experta really FOL? Isn't it just if-else?"  
> Answer: Experta implements forward chaining over a Working Memory of Facts — this is the operational semantics of propositional + first-order logic. `tired(user) ∧ exam_near(user, task)` is a conjunction of unary and binary predicates, exactly as in FOL. The difference from simple if-else is the inference engine: Experta uses RETE algorithm to match facts against rule patterns efficiently across many rules simultaneously.

**On M4 (A* + CSP):**
> "What is your A* heuristic and is it admissible?"  
> Answer: h(n) = sum of (urgency × priority) for remaining tasks. It is admissible because it never overestimates the actual cost to complete remaining tasks — the heuristic assumes every remaining task has zero scheduling conflicts, which is optimistic.

**On M5 (Planner):**
> "How is this different from just sorting tasks?"  
> Answer: STRIPS decomposition handles preconditions. If the system finds that `exam_revision` requires `materials_available`, and that precondition is not met, it automatically inserts a `gather_materials` subtask before. This is goal-directed planning, not sorting. The DAG also models dependencies: you cannot do `practice_mcq` before `read_chapter`.

**On M6 (Learning):**
> "What does the system actually learn?"  
> Answer: It learns mood-to-completion correlations. After 10+ sessions, RandomForest finds patterns like: "when user is tired AND task type is exercise AND duration > 45 min, probability of completion = 0.2". This prediction is used in the next session to flag that task as high-skip-risk and suggest a shorter version.

---

## 📝 REPORT STRUCTURE

When writing the academic report, use this structure:

```
1. Abstract (200 words)
2. Introduction — Why AI Life OS, problem statement
3. Literature Review — Compare with Todoist, Notion AI, Motion App
   (none implement classical AI from principles)
4. System Architecture — Pipeline diagram, 6 modules
5. Module Implementation
   5.1 M1: NLP Engine (Unit 1)
   5.2 M2: Decision Engine (Unit 3)
   5.3 M3: Memory System (Unit 3 + 5)
   5.4 M4: CSP Scheduler + A* (Unit 2)
   5.5 M5: Planner Agent (Unit 4)
   5.6 M6: Learning System (Unit 5)
6. Results — 3 demo scenarios with input/output
7. Syllabus Mapping Table
8. Conclusion + Future Work
9. References
```

---

## ⚠️ CRITICAL RULES FOR OPUS

1. **Never use the OpenAI API or any external LLM API.** Every decision must be computed by the modules above.
2. **Every rule in Experta must have a comment** explaining the FOL equivalent — examiners will read the code.
3. **Every A* step must log** the current state, g-score, h-score, and chosen node — this is the academic evidence.
4. **The pipeline must produce an `explanation` field** that maps each output decision to the specific rule or algorithm that produced it.
5. **SQLite first** — do not set up PostgreSQL until the full system works locally. Migration to Postgres is a 2-line change with SQLAlchemy.
6. **Build tests before the full frontend** — a working API with clear test output is worth more in a viva than a pretty UI with broken logic.
7. **Comments must mention syllabus units** — e.g., `# Unit 2: A* heuristic function — h(n) = admissible estimate`

---

## 📊 SYLLABUS COVERAGE MAP

| Unit | Topic | Module | Implementation |
|------|-------|--------|----------------|
| Unit 1 | Intelligent Agents | M1 NLP + Agent Core | Perceive (NLP) → Decide (Rules) → Act (Schedule) |
| Unit 1 | ML / Deep Learning | M1 Intent Detection | sentence-transformers cosine similarity |
| Unit 2 | State Space Search | M4 A* | Task ordering as state-space graph |
| Unit 2 | Informed Search (A*) | M4 A* | Priority heuristic h(n) |
| Unit 2 | CSP | M4 CSP Scheduler | python-constraint hard/soft constraints |
| Unit 2 | Backtracking | M4 CSP | Built into constraint solver |
| Unit 3 | Propositional Logic | M2 Decision Engine | IF-THEN rule structure |
| Unit 3 | First-Order Logic | M2 + M3 | Predicate facts: `tired(user)`, `exam_near(user, task)` |
| Unit 3 | Forward Chaining | M2 Experta | RETE algorithm over Working Memory |
| Unit 4 | STRIPS Planning | M5 Planner | Preconditions + Effects + Actions |
| Unit 4 | Plan Space | M5 DAG | NetworkX DiGraph execution DAG |
| Unit 4 | Task Networks | M5 Decomposer | Goal → subtask decomposition |
| Unit 5 | Supervised Learning | M6 Pattern Learner | RandomForest mood→completion |
| Unit 5 | Reinforcement Learning | M6 RL Agent (bonus) | Q-learning reward loop |
| Unit 5 | Minimax (bonus) | M6 RL Agent | Priority conflict resolution |

---

*Built by Abhinav Teja · SRM University AP · B.Tech CSE (AI & ML)*  
*This document is the single source of truth for developing AI Life OS from scratch.*

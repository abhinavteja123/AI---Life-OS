"""
M1 · Hybrid NER + smart task extraction (Unit 1: NLP).

Combines two extraction strategies:
  1. Dependency-parsing-based extraction (spaCy) — uses syntactic
     structure to identify task phrases, verb objects, and prepositional
     attachments. More robust for ambiguous inputs.
  2. Regex-based conjunction splitting + count expansion — handles
     colloquial patterns like "AI lab record and also AI project" that
     dependency parsers may not segment correctly.

Detects temporal context: 'X after break' → post_break_tasks ordering signal.
"""
from __future__ import annotations

import re
from typing import Any

# Detect "X after a(n optional) break/rest" patterns
# Pattern A: "after a 30 mins break, do X" → capture X (task comes AFTER the phrase)
_POST_BREAK_RE = re.compile(
    r"(?:after\s+(?:a\s+)?(?:\d+\s*(?:mins?|minutes?|hours?)?\s*)?(?:break|rest|nap|coffee|tea|snack))\s+(.+?)(?:\.|$)",
    re.I,
)
# Pattern B: "X that I will do after a 30 mins break" → capture X (task comes BEFORE the phrase)
_PRE_AFTER_BREAK_RE = re.compile(
    r"(?:and|,|also|more|moreover)\s+(.+?)\s+(?:that\s+)?(?:i\s+will\s+|i'?ll\s+|to\s+)?(?:do\s+|finish\s+|complete\s+)?after\s+(?:a\s+)?(?:\d+\s*(?:mins?|minutes?|hours?)?\s*)?(?:break|rest|nap)",
    re.I,
)
# Extract break duration: "30 mins break" or "after a 20 minute break"
_BREAK_DUR_RE = re.compile(
    r"(\d+)\s*(?:mins?|minutes?)\s*(?:break|rest|nap)",
    re.I,
)

# ── spaCy (optional) ────────────────────────────────────────────────────────
_SPACY = None


def _get_nlp():
    global _SPACY
    if _SPACY is not None:
        return _SPACY
    try:
        import spacy
        _SPACY = spacy.load("en_core_web_sm")
    except OSError:
        _SPACY = None
    return _SPACY


# ── Dependency-parsing-based extraction ──────────────────────────────────────
# Uses spaCy's syntactic parse to identify task phrases from verb objects,
# prepositional attachments, and compound nouns. More robust than pure regex
# for sentences like "I need to prepare for the machine learning exam and
# also finish the DIP assignment".

_TASK_VERBS = {
    "have", "need", "want", "plan", "must", "should", "finish", "complete",
    "do", "prepare", "study", "revise", "read", "write", "submit", "attend",
    "practice", "review", "solve", "work", "start", "begin",
}


def _extract_from_dependency_parse(doc) -> list[str]:
    """Extract candidate task phrases using dependency parsing."""
    tasks: list[str] = []

    for token in doc:
        # Look for task verbs — their objects are likely task phrases
        if token.lemma_ in _TASK_VERBS:
            # Get the direct object or prepositional object
            for child in token.children:
                if child.dep_ in ("dobj", "pobj", "attr"):
                    # Build the full phrase including compound nouns and adjectives
                    phrase = _build_phrase(child)
                    if phrase and len(phrase) > 2:
                        tasks.append(phrase)
                # Handle "to prepare for X" — preposition attached to verb
                elif child.dep_ == "prep":
                    for grandchild in child.children:
                        if grandchild.dep_ == "pobj":
                            phrase = _build_phrase(grandchild)
                            if phrase and len(phrase) > 2:
                                tasks.append(phrase)

        # Also capture open clausal complements: "I have to study ML"
        if token.dep_ == "xcomp" and token.head.lemma_ in _TASK_VERBS:
            phrase = _build_phrase(token)
            if phrase and len(phrase) > 2:
                tasks.append(phrase)

    return tasks


def _build_phrase(token) -> str:
    """Build a noun phrase from a head token, including compounds, amods, and nmods."""
    parts = []
    for child in token.children:
        if child.dep_ in ("compound", "amod", "nmod", "nummod"):
            parts.append(child.text)
    parts.append(token.text)
    return " ".join(parts).strip()


# ── Keyword tables for task classification ───────────────────────────────────
STUDY_KEYWORDS = re.compile(
    r"\b(exam|exams|test|quiz|assignment|assignments|record|report|lab|project|"
    r"deadline|deadlines|dip|revision|study|read|chapter|mcq|homework|submission|viva|presentation|"
    r"notes|lecture|tutorial|coursework|thesis|research|programming|coding|internship|"
    r"mathematics|physics|chemistry|biology|algorithm|data\s*structure)\b",
    re.I,
)

EXERCISE_KEYWORDS = re.compile(
    r"\b(gym|workout|run|running|jog|jogging|exercise|fitness|cycling|swimming|"
    r"yoga|walk|walking|sports|cricket|football|basketball|training|lift|lifting)\b",
    re.I,
)

BREAK_KEYWORDS = re.compile(
    r"\b(break|rest|nap|relax|relaxing|chill|chilling|sleep|snack|eat|eating|"
    r"lunch|dinner|breakfast|coffee|tea|pause)\b",
    re.I,
)

GENERAL_KEYWORDS = re.compile(
    r"\b(call|calls|meeting|meetings|interview|shopping|clean|cleaning|laundry|"
    r"cook|cooking|travel|commute|errands|work|task|job|chore|personal|family|"
    r"friends|parent|parents|visit|visiting|doctor|appointment)\b",
    re.I,
)

# ── Duration patterns ─────────────────────────────────────────────────────────
DURATION_RE = re.compile(
    r"\b(\d+)\s*(minutes?|mins?|hours?|hrs?|h)\b", re.I
)

# ── Fixed-time patterns (e.g. "meeting at 21:00", "call at 3pm") ──────────────
FIXED_TIME_RE = re.compile(
    r"\bat\s+(\d{1,2}):(\d{2})\b"    # "at 21:00", "at 9:30"
    r"|\bat\s+(\d{1,2})\s*(am|pm)\b",  # "at 3pm", "at 9 am"
    re.I,
)

# ── Date/deadline patterns ────────────────────────────────────────────────────
DEADLINE_RE = re.compile(
    r"\b(tomorrow|today|tonight|this\s+evening|this\s+week|next\s+week|"
    r"in\s+\d+\s+days?|by\s+\w+day)\b",
    re.I,
)

# ── Multi-day deadline pattern ───────────────────────────────────────────────
# Detects "exam in 5 days", "deadline in 3 days", "project due in 2 days"
_MULTI_DAY_RE = re.compile(
    r"\b(exam|test|quiz|assignment|project|deadline|submission|viva|presentation|"
    r"report|lab\s*record)\s+(?:in\s+)?(\d+)\s+days?\b",
    re.I,
)
# Alternative: "in X days I have exam"
_MULTI_DAY_ALT_RE = re.compile(
    r"\bin\s+(\d+)\s+days?\s+(?:i\s+have\s+|i\s+need\s+to\s+|i\s+must\s+)?"
    r"(?:an?\s+)?(exam|test|quiz|assignment|project|deadline|submission|viva|presentation|report)\b",
    re.I,
)

# ── Count words ───────────────────────────────────────────────────────────────
COUNT_RE = re.compile(
    r"\b(one|two|three|four|five|six|seven|eight|nine|ten|\d+)\s+"
    r"(assignments?|tasks?|projects?|subjects?|exams?|reports?|labs?|chapters?|"
    r"exercises?|lectures?|quizzes?|tests?|presentations?|tutorials?|problems?|"
    r"questions?|worksheets?|modules?|units?|topics?|papers?)\b",
    re.I,
)
COUNT_MAP = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
    "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
}

# ── Sentence splitter (split BEFORE conjunction split) ───────────────────────
_SENTENCE_RE = re.compile(r"[.!?]\s+")

# ── Conjunction splitter ──────────────────────────────────────────────────────
SPLIT_RE = re.compile(
    r"\s*(?:\band\s+also\b|\balso\b|\band\b|\bbut\b|\bhowever\b|,\s*|\bplus\b|\bthen\b|\bafter\s+that\b|\bmore\b|\bmoreover\b|\badditionally\b)\s*",
    re.I,
)

# ── Noise phrases to strip ────────────────────────────────────────────────────
NOISE_RE = re.compile(
    r"\b(i\s+have|i\s+need\s+to|i\s+want\s+to|i\s+plan\s+to|i\s+am|i'm|"
    r"i\s+feel|i\s+will|i\s+guess|going\s+to|need\s+to|have\s+to|want\s+to|plan\s+to|"
    r"after|before|then|also|plus|that|which|who|really|very|so|too|"
    r"full|quite|super|totally|extremely|absolutely|currently|now|today|"
    r"this|the|a|an|some|many|few|lot\s+of|lots\s+of|stuff|man|dude|"
    r"probably|maybe|perhaps|idk|uhh|umm|like|just|or\s+something|"
    r"nothing|everything|anything|something|should|could|would|gotta|"
    r"completely|entirely|basically)\b",
    re.I,
)

# ── Pure-sentiment words that should NEVER become task names ─────────────────
# If a clause contains ONLY these words after noise stripping, it is a mood
# signal for M1 sentiment, not an actionable task.
_PURE_SENTIMENT_WORDS = re.compile(
    r"^(tired|exhausted|sleepy|drained|fatigued|drowsy|stressed|anxious|"
    r"worried|overwhelmed|motivated|energetic|pumped|happy|sad|depressed|"
    r"burned\s*out|burnt\s*out|stressed\s+out|freaking\s+out|"
    r"great|okay|fine|bad|awful|terrible|good|bored|lazy|sick|"
    r"feeling\s+.*|not\s+okay|low\s+energy|no\s+energy|"
    r"woke\s+up\s+.*|bit\s+\w+|little\s+\w+|"
    r"out\s+completely|completely|out|urgent)$",
    re.I,
)


def _parse_duration_mins(text: str) -> int | None:
    """Extract explicit duration from a clause, return minutes."""
    m = DURATION_RE.search(text)
    if not m:
        return None
    n = int(m.group(1))
    unit = m.group(2).lower()
    return n * 60 if unit.startswith("h") else n


def _classify_clause(clause: str) -> str:
    """Return task type: study / exercise / break / general.
    
    Priority: study > exercise > general > break
    Exception: if clause has BOTH a break word (dinner/lunch) AND a general
    action verb (cook/clean), classify as general (cooking dinner is a task,
    not a rest break).
    """
    has_break = bool(BREAK_KEYWORDS.search(clause))
    has_general = bool(GENERAL_KEYWORDS.search(clause))
    has_study = bool(STUDY_KEYWORDS.search(clause))
    has_exercise = bool(EXERCISE_KEYWORDS.search(clause))

    # Study keywords win over everything
    if has_study:
        return "study"
    if has_exercise:
        return "exercise"
    # If both break and general keywords present, general wins
    # (e.g. "cook dinner" → cooking, not break)
    if has_general:
        return "general"
    if has_break:
        return "break"
    return "general"


def _clean_clause(clause: str) -> str:
    """Strip noise words, return meaningful task name."""
    c = NOISE_RE.sub(" ", clause).strip()
    c = re.sub(r"\s{2,}", " ", c)
    # Remove leading/trailing small words
    c = re.sub(r"^(to|do|the|a|an)\s+", "", c, flags=re.I)
    return c.strip()[:80]


def _default_duration(task_type: str) -> int:
    """Sensible default durations by type."""
    return {"study": 90, "exercise": 60, "break": 20, "general": 60}.get(task_type, 60)


def _expand_counts(text: str) -> list[str]:
    """
    '3 assignments' → ['Assignment 1', 'Assignment 2', 'Assignment 3']
    '5 deadlines'   → ['Deadline (5 tasks)']  — single grouped task for clean display
    Returns list of expanded task strings (or empty if no count found).
    """
    expanded = []
    for m in COUNT_RE.finditer(text):
        count_word = m.group(1).lower()
        item = m.group(2).lower().rstrip("s")  # singular
        try:
            count = COUNT_MAP.get(count_word) or int(count_word)
        except ValueError:
            count = 1
        # For 'deadlines', 'tasks', 'projects' with count > 3,
        # create a single grouped task instead of N individual blocks
        if count > 3 or item in ("deadline", "task", "project", "paper", "topic"):
            label = f"{item.title()} ({count} tasks)" if count > 1 else item.title()
            expanded.append(label)
        else:
            count = min(count, 6)  # cap at 6
            for i in range(1, count + 1):
                expanded.append(f"{item.title()} {i}" if count > 1 else item.title())
    return expanded


# ── Duration from context ────────────────────────────────────────────────────
def _extract_context_duration(full_text: str, clause: str) -> int | None:
    """Try to extract a duration mentioned near a clause."""
    # Look for 'X mins break' or 'after a 30 min break'
    m = DURATION_RE.search(clause)
    if m:
        n = int(m.group(1))
        unit = m.group(2).lower()
        return n * 60 if unit.startswith("h") else n
    return None


def _extract_deadlines(text: str) -> list[str]:
    found: list[str] = []
    for m in DEADLINE_RE.finditer(text):
        found.append(m.group(0).strip().lower())
    return list(dict.fromkeys(found))


def extract(text: str) -> dict[str, Any]:
    """
    Structured entities for downstream modules.
    Hybrid extraction: regex conjunction splitting + count expansion
    (primary strategy) supplemented by dependency-parsing (spaCy) for
    ambiguous inputs where regex may miss task phrases.
    """
    deadlines = _extract_deadlines(text)
    dur_by_task: dict[str, int] = {}
    tasks: list[str] = []

    # Step 1: expand count phrases first (they become separate tasks)
    expanded_from_counts = _expand_counts(text)

    # Step 2: split on sentence boundaries FIRST, then conjunctions
    sentences = [s.strip() for s in _SENTENCE_RE.split(text) if s.strip()]
    if not sentences:
        sentences = [text]
    raw_clauses_all: list[str] = []
    for sent in sentences:
        parts = [c.strip() for c in SPLIT_RE.split(sent) if c.strip()]
        raw_clauses_all.extend(parts)
    raw_clauses = raw_clauses_all

    # Step 3: build tasks from clauses
    seen: set[str] = set()
    task_types: dict[str, str] = {}

    for clause in raw_clauses:
        # Check if this clause is a count phrase (already expanded)
        is_count = bool(COUNT_RE.search(clause))
        if is_count:
            # ── FIX: compound clause extraction ──────────────────────────

            # A clause like "gym planned have 2 assignments i have to manage"
            # contains BOTH a non-count task ("gym") AND a count phrase
            # ("2 assignments"). Extract non-count task keywords FIRST,
            # then expand the count phrase. Without this, gym is silently lost.
            _pre_count_keywords = {
                **{kw: lbl for kw, lbl in _EXERCISE_LABELS.items()},
                **{kw: lbl for kw, lbl in _GENERAL_LABELS.items()},
            }
            clause_low = clause.lower()
            for kw, label in _pre_count_keywords.items():
                if kw in clause_low and label not in seen:
                    seen.add(label)
                    tasks.append(label)
                    task_type_for_kw = "exercise" if kw in _EXERCISE_LABELS else "general"
                    task_types[label] = task_type_for_kw
                    dur_by_task[label] = _default_duration(task_type_for_kw)

            # Now expand the count phrase as usual
            for name in _expand_counts(clause):
                if name not in seen:
                    seen.add(name)
                    tasks.append(name)
                    task_types[name] = "study"  # assignments/labs/reports → study
                    dur = _extract_context_duration(text, clause) or _default_duration("study")
                    dur_by_task[name] = dur
            continue

        # Check if clause is purely emotional/descriptive (no task content)
        task_type = _classify_clause(clause)
        cleaned = _clean_clause(clause)

        # Skip very short clauses
        if len(cleaned) < 3:
            continue

        # Skip clauses that are ONLY a sentiment/mood word after noise stripping.
        # e.g. "I'm tired" → cleaned = "tired" → this is mood info, not a task.
        # The sentiment analyzer already captures this; adding it as a task is wrong.
        if _PURE_SENTIMENT_WORDS.match(cleaned.strip()):
            continue

        # Break tasks — get their explicit duration from the clause
        if task_type == "break":
            # Only add a break task if not already present
            break_key = "break"
            if break_key not in seen:
                seen.add(break_key)
                tasks.append("break")
                task_types["break"] = "break"
                explicit_dur = _extract_context_duration(text, clause)
                dur_by_task["break"] = explicit_dur or 20
            continue

        # Generate a concise task name
        # Try to extract a meaningful keyword from the clause
        name = _make_task_name(clause, task_type)
        if not name or len(name) < 3:
            continue

        # Deduplicate
        key = name.lower()
        if key in seen:
            continue
        seen.add(key)
        tasks.append(name)
        task_types[name] = task_type
        explicit_dur = _extract_context_duration(text, clause)
        dur_by_task[name] = explicit_dur or _default_duration(task_type)

    # Merge in count-expanded tasks that weren't caught from clauses
    for name in expanded_from_counts:
        key = name.lower()
        if key not in seen:
            seen.add(key)
            tasks.append(name)
            task_types[name] = "study"
            dur_by_task[name] = _default_duration("study")

    # ── Dependency-parsing supplementation ──────────────────────────────────
    # If spaCy is available and regex extraction found fewer than expected
    # tasks, supplement with dependency-parsed phrases. This catches tasks
    # that regex splitting misses (e.g. compound objects of a single verb).
    nlp = _get_nlp()
    if nlp and len(tasks) < 2:
        doc = nlp(text)
        dep_phrases = _extract_from_dependency_parse(doc)
        for phrase in dep_phrases:
            # Classify and add only if not already captured by regex
            phrase_type = _classify_clause(phrase)
            cleaned_phrase = _clean_clause(phrase)
            if len(cleaned_phrase) < 3:
                continue
            name = _make_task_name(phrase, phrase_type) or cleaned_phrase
            key = name.lower()
            if key not in seen and key not in (t.lower() for t in tasks):
                seen.add(key)
                tasks.append(name)
                task_types[name] = phrase_type
                dur_by_task[name] = _default_duration(phrase_type)

    # Fallback if nothing extracted
    if not tasks:
        tasks = ["focus block"]
        task_types["focus block"] = "study"
        dur_by_task["focus block"] = 60

    # Priority signals
    priority_signals = []
    if re.search(r"\bexam\b", text, re.I):
        priority_signals.append("exam")
    if re.search(r"\bassignment", text, re.I):
        priority_signals.append("assignment")
    if re.search(r"\bdeadline\b|\burgent\b|\basap\b", text, re.I):
        priority_signals.append("deadline")

    # Raw entities from spaCy
    raw_entities: list[dict[str, Any]] = []
    nlp = _get_nlp()
    if nlp:
        doc = nlp(text)
        for ent in doc.ents:
            raw_entities.append({"text": ent.text, "label": ent.label_})

    # ── Detect post-break ordering constraint ──────────────────────────────
    post_break_tasks: list[str] = []
    explicit_break_duration: int | None = None

    # Extract explicit break duration if mentioned ("30 mins break")
    dur_m = _BREAK_DUR_RE.search(text)
    if dur_m:
        explicit_break_duration = int(dur_m.group(1))

    # Pattern A: "after a 30 mins break, do assignments" → tasks come AFTER the keyword
    m = _POST_BREAK_RE.search(text)
    if m:
        after_clause = m.group(1).strip()
        for t in tasks:
            tl = t.lower()
            if tl in after_clause.lower() or after_clause.lower() in tl:
                post_break_tasks.append(t)
        for t in tasks:
            if any(kw in after_clause.lower() for kw in ["assignment", "task", "project", "homework", "report"]):
                if t not in post_break_tasks and "assignment" in t.lower():
                    post_break_tasks.append(t)

    # Pattern B: "3 assignments that I will do after a break" → tasks come BEFORE the keyword
    # Strategy: find the clause containing "after ... break" and extract task words from it
    if not post_break_tasks:
        # Find the fragment containing "after ... break"
        after_idx = text.lower().find("after")
        if after_idx > 0:
            # Walk backwards to the nearest conjunction (and, ,, also, more)
            prefix = text[:after_idx].lower()
            # Find last conjunction boundary
            last_conj = -1
            for conj in [" and ", ", ", " also ", " more ", " moreover "]:
                idx = prefix.rfind(conj)
                if idx > last_conj:
                    last_conj = idx + len(conj)
            if last_conj > 0:
                local_clause = text[last_conj:after_idx].strip().lower()
            else:
                local_clause = prefix.strip()
            # Remove filler words
            local_clause = re.sub(r"\b(that|i\s+will|i'll|do|full|tired|to|i)\b", "", local_clause, flags=re.I).strip()
            # Match extracted tasks against this local clause
            for t in tasks:
                tl = t.lower()
                if tl in local_clause:
                    post_break_tasks.append(t)
                elif re.match(r"^(assignment|task|homework|report|project)\s*\d+$", tl, re.I):
                    root = tl.split()[0]
                    if root in local_clause:
                        post_break_tasks.append(t)

    # ── Detect fixed-time constraints ("meeting at 21:00") ─────────────
    # Maps task name → start time in minutes from midnight.
    fixed_times: dict[str, int] = {}
    for clause in raw_clauses:
        m = FIXED_TIME_RE.search(clause)
        if not m:
            continue
        # Parse the time
        if m.group(1) is not None:              # "at 21:00" format
            h, mins = int(m.group(1)), int(m.group(2))
        elif m.group(3) is not None:            # "at 3pm" format
            h = int(m.group(3))
            ampm = (m.group(4) or "am").lower()
            if ampm == "pm" and h < 12:
                h += 12
            elif ampm == "am" and h == 12:
                h = 0
            mins = 0
        else:
            continue
        start_minutes = h * 60 + mins
        # Find which extracted task this fixed time belongs to.
        # Strip the time pattern from the clause first to avoid false matches
        # (e.g. "assignment 1" matching "21:00" via the digit "1").
        clause_stripped = FIXED_TIME_RE.sub("", clause).lower().strip()
        best_match = None
        best_score = 0
        for t in tasks:
            tl = t.lower()
            # Also strip time from the task name (e.g. "doctor appointment at 3pm" → "doctor appointment")
            tl_stripped = FIXED_TIME_RE.sub("", tl).strip()
            # Full task name match (highest priority)
            if tl in clause_stripped or tl_stripped in clause_stripped or clause_stripped in tl_stripped:
                score = len(tl_stripped) + 100  # bonus for exact substring match
                if score > best_score:
                    best_score = score
                    best_match = t
        if best_match:
            fixed_times[best_match] = start_minutes

    return {
        "tasks": tasks,
        "task_types": task_types,
        "deadlines": deadlines,
        "durations": dur_by_task,
        "priority_signals": priority_signals,
        "raw_entities": raw_entities,
        "post_break_tasks": post_break_tasks,
        "explicit_break_duration": explicit_break_duration,  # override default 20min
        "multi_day_deadline": _extract_multi_day_deadline(text),  # for M5 multi-day planner
        "fixed_times": fixed_times,  # task_name → start_minutes (e.g. {"meeting": 1260})
    }


def _extract_multi_day_deadline(text: str) -> dict[str, Any] | None:
    """Detect multi-day deadline patterns like 'ML exam in 5 days'."""
    m = _MULTI_DAY_RE.search(text)
    if m:
        return {"task_type": m.group(1).lower(), "days": int(m.group(2))}
    m = _MULTI_DAY_ALT_RE.search(text)
    if m:
        return {"task_type": m.group(2).lower(), "days": int(m.group(1))}
    return None


# ── Keyword-based concise naming ─────────────────────────────────────────────
_STUDY_LABELS = {
    "lab": "lab record", "record": "lab record", "report": "report",
    "assignment": "assignment", "project": "project", "dip": "DIP assignment",
    "exam": "exam prep", "deadline": "deadline tasks",
    "revision": "revision", "notes": "notes",
    "lecture": "lecture", "coding": "coding", "programming": "programming",
    "research": "research", "thesis": "thesis", "viva": "viva prep",
    "presentation": "presentation", "chapter": "chapter review",
    "homework": "homework", "submission": "submission",
    "internship": "internship task",
}
_EXERCISE_LABELS = {
    "gym": "gym", "workout": "workout", "run": "running", "jog": "jogging",
    "yoga": "yoga", "cycling": "cycling", "swimming": "swimming",
    "walk": "walking", "cricket": "cricket", "football": "football",
}
_GENERAL_LABELS = {
    "call": "call", "meeting": "meeting", "shopping": "shopping",
    "clean": "cleaning", "cook": "cooking", "laundry": "laundry",
    "interview": "interview", "travel": "travel", "errands": "errands",
    "parent": "family visit", "family": "family time", "friend": "social time",
    "visit": "family visit", "visiting": "family visit",
    "doctor": "doctor appointment", "appointment": "appointment",
}


def _make_task_name(clause: str, task_type: str) -> str:
    low = clause.lower()

    if task_type == "study":
        for kw, label in _STUDY_LABELS.items():
            if kw in low:
                # Try to include a qualifier (AI, DIP, ML, etc.)
                qualifier = _extract_qualifier(clause)
                # Avoid duplicate: if qualifier is already part of the label, skip
                if qualifier and qualifier.lower() in label.lower():
                    return label
                return f"{qualifier} {label}".strip() if qualifier else label
        # fallback: cleaned clause
        cleaned = _clean_clause(clause)
        return cleaned[:50] if len(cleaned) > 3 else ""

    if task_type == "exercise":
        for kw, label in _EXERCISE_LABELS.items():
            if kw in low:
                return label
        return "workout"

    if task_type == "general":
        for kw, label in _GENERAL_LABELS.items():
            if kw in low:
                return label
        cleaned = _clean_clause(clause)
        return cleaned[:50] if len(cleaned) > 3 else ""

    return _clean_clause(clause)[:50]


def _extract_qualifier(clause: str) -> str:
    """Extract subject/topic qualifier like AI, ML, DIP, CS, etc."""
    qualifiers = re.findall(
        r"\b(AI|ML|DIP|CS|EC|EE|data\s*science|machine\s*learning|deep\s*learning|"
        r"computer\s*vision|algorithms?|networks?|database|software|hardware|"
        r"mathematics?|physics|chemistry|biology|english|economics?)\b",
        clause,
        re.I,
    )
    return qualifiers[0].upper() if qualifiers else ""

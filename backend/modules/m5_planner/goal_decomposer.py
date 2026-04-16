"""M5 · Goal → subtask labels (Unit 4: task networks).
Expanded mapping for lab records, projects, DIP assignments, coding etc.
"""

TASK_LIBRARY_KEYS = (
    "exam_revision",
    "lab_record",
    "project",
    "dip_assignment",
    "coding",
    "gym",
    "break",
    "assignment",
    "reading",
    "internship",
    "social",
    "presentation",
    "notes",
)


def map_task_name_to_goal(task_name: str) -> str:
    """Map a natural task name to a TASK_LIBRARY key."""
    low = task_name.lower()

    # Exercise
    if any(x in low for x in ("gym", "workout", "run", "jog", "yoga", "cycling", "swim", "exercise", "fitness", "sport")):
        return "gym"

    # Break / rest
    if any(x in low for x in ("break", "rest", "nap", "relax", "coffee", "tea", "snack")):
        return "break"

    # Lab record (most specific — check before "assignment")
    if any(x in low for x in ("lab record", "lab report", "lab")):
        return "lab_record"

    # Project  
    if "project" in low:
        return "project"

    # DIP / specific subject assignments
    if any(x in low for x in ("dip", "digital image")):
        return "dip_assignment"

    # Coding / programming
    if any(x in low for x in ("code", "coding", "programming", "algorithm", "debug")):
        return "coding"

    # Presentation / viva
    if any(x in low for x in ("presentation", "viva", "seminar", "slides", "powerpoint")):
        return "presentation"

    # Notes
    if any(x in low for x in ("notes", "note", "lecture", "summary")):
        return "notes"

    # Assignment (generic)
    if any(x in low for x in ("assignment", "homework", "submission")):
        return "assignment"

    # Exam revision
    if any(x in low for x in ("exam", "revision", "test", "mcq", "quiz")):
        return "exam_revision"

    # Reading
    if any(x in low for x in ("read", "book", "chapter", "textbook")):
        return "reading"

    # Social
    if any(x in low for x in ("parent", "visit", "social", "friend", "family", "party")):
        return "social"

    # Internship / work
    if any(x in low for x in ("intern", "office", "work", "job", "client")):
        return "internship"

    # Fallback: treat as assignment
    return "assignment"

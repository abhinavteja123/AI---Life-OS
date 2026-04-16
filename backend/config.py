"""
AI Life OS — configuration and thresholds.
"""
import os
from pathlib import Path

# Load .env file automatically (from project root)
try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).resolve().parent.parent / ".env"
    load_dotenv(dotenv_path=_env_path, override=False)
except ImportError:
    pass  # python-dotenv not installed; rely on shell env vars

# Paths
BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{PROJECT_ROOT / 'ailifeos.db'}")

# Scheduling
DAY_START_HOUR = 8
DAY_END_HOUR = 23
SLOT_MINUTES = 30
DEFAULT_USER_ID = "default_user"

# Workload / energy
TIRED_WORKLOAD_CAP_HOURS = 5
LOW_ENERGY_THRESHOLD = 0.3
MANDATORY_BREAK_MINUTES = 20
OVERLOAD_HOURS_TRIGGER_CSP = 6
STRESSED_TASK_LIMIT = 4
OPTIONAL_TASK_ENERGY_FLOOR = 0.4

# A* logging (Unit 2: informed search evidence)
ASTAR_LOG_MAX_ENTRIES = 500

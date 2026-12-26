import base64
import os
from pathlib import Path

DATABASE_URL = os.environ["DATABASE_URL"]
DEFAULT_EXPIRY_HOURS = int(os.environ.get("DEFAULT_EXPIRY_HOURS", "24"))
MASTER_KEY = base64.b64decode(os.environ["MASTER_KEY"])

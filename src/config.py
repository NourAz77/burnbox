import base64
import os

DATABASE_URL = os.environ["DATABASE_URL"]
DEFAULT_EXPIRY_HOURS = int(os.environ.get("DEFAULT_EXPIRY_HOURS", "24"))
MASTER_KEY = base64.b64decode(os.environ["MASTER_KEY"])
SECRET_KEY = os.environ["SECRET_KEY"]
ALGORITHM = os.environ["ALGORITHM"]
ACCESS_TOKEN_EXPIRE_MINUTES = float(os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"])
ORIGIN_URL = os.environ["ORIGIN_URL"]

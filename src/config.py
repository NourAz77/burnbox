import base64
import os

DATABASE_URL = os.environ["DATABASE_URL"]
DEFAULT_EXPIRY_HOURS = int(os.environ.get("DEFAULT_EXPIRY_HOURS", "24"))
MAX_UPLOAD_MB = int(os.environ.get("MAX_UPLOAD_MB", "25"))
MASTER_KEY = base64.b64decode(os.environ["MASTER_KEY"])
SECRET_KEY = os.environ["SECRET_KEY"]
ALGORITHM = os.environ["ALGORITHM"]
ACCESS_TOKEN_EXPIRE_MINUTES = float(os.environ["ACCESS_TOKEN_EXPIRE_MINUTES"])
ORIGIN_URL = os.environ["ORIGIN_URL"]
SMTP_HOST = os.environ.get("SMTP_HOST", "localhost")
SMTP_PORT = int(os.environ.get("SMTP_PORT", "1025"))
MAIL_FROM = os.environ.get("MAIL_FROM", "deaddrop@localhost")

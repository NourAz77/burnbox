import os

# config.py requires a URL at import time; the tests never connect to it.
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://localhost/unused")

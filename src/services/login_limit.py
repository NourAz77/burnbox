from datetime import datetime, timedelta
from threading import Lock

from errors import TooManyLogins
from utils.time import now

MAX_FAILED_LOGINS = 5
LOGIN_WINDOW = timedelta(minutes=15)

failed_logins: dict[tuple[str, str], list[datetime]] = {}
lock = Lock()


def remove_old_failures() -> None:
    oldest = now() - LOGIN_WINDOW
    for key, times in list(failed_logins.items()):
        recent = [time for time in times if time > oldest]
        if recent:
            failed_logins[key] = recent
        else:
            del failed_logins[key]


def check_login_allowed(ip: str, email: str) -> None:
    with lock:
        remove_old_failures()
        if len(failed_logins.get((ip, email), [])) >= MAX_FAILED_LOGINS:
            raise TooManyLogins


def add_failed_login(ip: str, email: str) -> None:
    with lock:
        failed_logins.setdefault((ip, email), []).append(now())


def clear_failed_logins(ip: str, email: str) -> None:
    with lock:
        failed_logins.pop((ip, email), None)

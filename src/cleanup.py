from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from sqlmodel import Session

from database import engine
from services.file import files_clean_up


def run_clean_up():
    with Session(engine) as session:
        files_clean_up(session)


scheduler = BackgroundScheduler()
scheduler.add_job(run_clean_up, CronTrigger(day="*/1"))

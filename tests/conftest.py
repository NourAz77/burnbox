import base64
import os
from datetime import UTC

os.environ.update(
    DATABASE_URL="sqlite://",
    DEFAULT_EXPIRY_HOURS="24",
    MAX_UPLOAD_MB="1",
    MASTER_KEY=base64.b64encode(b"0" * 32).decode(),
    SECRET_KEY="test-secret-key-that-is-long-enough",
    ALGORITHM="HS256",
    ACCESS_TOKEN_EXPIRE_MINUTES="30",
    ORIGIN_URL="http://testserver",
)

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import event
from sqlalchemy.orm.attributes import set_committed_value
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine

from database import get_session
from main import app
from models import File, Target
from services.login_limit import failed_logins


@event.listens_for(File, "load")
def _restore_timezone(file, _context):
    set_committed_value(file, "expires_at", file.expires_at.replace(tzinfo=UTC))


@event.listens_for(Target, "load")
def _restore_otp_timezone(target, _context):
    if target.otp_expires_at is not None:
        expires_at = target.otp_expires_at.replace(tzinfo=UTC)
        set_committed_value(target, "otp_expires_at", expires_at)


@pytest.fixture(autouse=True)
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr("services.target.send_mail", lambda *mail: sent.append(mail))
    return sent


@pytest.fixture(autouse=True)
def reset_login_limit():
    failed_logins.clear()


@pytest.fixture
def engine():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def client(engine):
    def override():
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = override
    yield TestClient(app)
    app.dependency_overrides.clear()

import re
from datetime import timedelta
from urllib.parse import parse_qs, urlparse
from uuid import UUID, uuid4

import pytest
from sqlmodel import Session, select

from errors import MailFailed
from models import File, Target
from services.login_limit import failed_logins
from utils.time import now

RECIPIENT = "safa@example.com"
PASSWORD = "secret-password"


def sign_up(client, email):
    credentials = {"email": email, "password": PASSWORD}
    assert client.post("/users", json=credentials).status_code == 200
    response = client.post("/token", data={"username": email, "password": PASSWORD})
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def owner(client):
    return sign_up(client, "owner@example.com")


@pytest.fixture
def file_id(client, owner):
    response = client.post(
        "/files",
        files={"file": ("été.txt", b"hello", "text/plain")},
        headers=owner,
    )
    assert response.status_code == 200
    return response.json()["id"]


def get_code(client, outbox, token):
    response = client.post("/codes", json={"token": token})
    assert response.status_code == 204
    to, _, body = outbox[-1]
    assert to == RECIPIENT
    return re.search(r"\d{6}", body).group()


def skip_time(engine, delta):
    with Session(engine) as session:
        for target in session.exec(select(Target)):
            target.otp_expires_at -= delta
        session.commit()


@pytest.fixture
def share(client, owner, file_id, outbox):
    def _share():
        response = client.post(
            f"/files/{file_id}/targets", json={"email": RECIPIENT}, headers=owner
        )
        assert response.status_code == 200
        assert response.json().keys() == {"url"}
        url = response.json()["url"]
        to, _, body = outbox[-1]
        assert to == RECIPIENT
        assert url in body
        query = parse_qs(urlparse(url).query)
        assert query["file_id"] == [file_id]
        token = query["token"][0]
        otp = get_code(client, outbox, token)
        return {"email": RECIPIENT, "token": token, "otp": otp}

    return _share


def wrong_otp(params):
    return {**params, "otp": "000000" if params["otp"] != "000000" else "000001"}


def test_account_responses_hide_password_hash(client, owner):
    created = client.post(
        "/users", json={"email": "new@example.com", "password": PASSWORD}
    )
    me = client.get("/users/me", headers=owner)

    assert created.json().keys() == {"id", "email"}
    assert me.json().keys() == {"id", "email"}


def test_duplicate_email(client, owner):
    response = client.post(
        "/users",
        json={"email": "owner@example.com", "password": "other-password"},
    )
    assert response.status_code == 409


@pytest.mark.parametrize("email", ["owner@example.com", "nobody@example.com"])
def test_bad_login(client, owner, email):
    response = client.post("/token", data={"username": email, "password": "wrong"})
    assert response.status_code == 401


@pytest.mark.parametrize("password", ["", "1234567", "x" * 129])
def test_password_length(client, password):
    body = {"email": "new@example.com", "password": password}
    assert client.post("/users", json=body).status_code == 422


def test_login_limit(client, owner):
    wrong = {"username": "owner@example.com", "password": "wrong"}
    right = {"username": "owner@example.com", "password": PASSWORD}
    for _ in range(5):
        assert client.post("/token", data=wrong).status_code == 401
    assert client.post("/token", data=right).status_code == 429

    for times in failed_logins.values():
        times[:] = [time - timedelta(minutes=16) for time in times]
    assert client.post("/token", data=right).status_code == 200


def test_successful_login_resets_the_limit(client, owner):
    wrong = {"username": "owner@example.com", "password": "wrong"}
    right = {"username": "owner@example.com", "password": PASSWORD}
    for _ in range(2):
        for _ in range(4):
            assert client.post("/token", data=wrong).status_code == 401
        assert client.post("/token", data=right).status_code == 200


@pytest.mark.parametrize(("extra", "expected"), [(0, 200), (1, 413)])
def test_upload_size_limit(client, owner, extra, expected):
    files = {"file": b"x" * (1024 * 1024 + extra)}
    response = client.post("/files", files=files, headers=owner)
    assert response.status_code == expected


def test_owner_routes_need_login(client, file_id):
    body = {"email": RECIPIENT}

    assert client.post("/files", files={"file": b"x"}).status_code == 401
    assert client.get(f"/files/{file_id}").status_code == 401
    assert client.post(f"/files/{file_id}/targets", json=body).status_code == 401


def test_other_owner_cannot_see_or_share_file(client, file_id):
    other = sign_up(client, "other@example.com")
    body = {"email": RECIPIENT}

    assert client.get(f"/files/{file_id}", headers=other).status_code == 404
    assert (
        client.post(f"/files/{file_id}/targets", json=body, headers=other).status_code
        == 404
    )


def test_file_id_errors(client, owner):
    assert client.get("/files/abc", headers=owner).status_code == 422
    assert client.get(f"/files/{uuid4()}", headers=owner).status_code == 404


def test_download(client, engine, share, file_id):
    params = share()
    response = client.post(f"/files/{file_id}/download", json=params)

    assert response.status_code == 200
    assert response.content == b"hello"
    with Session(engine) as session:
        target = session.exec(select(Target)).one()
        assert target.downloaded_at is not None
        assert params["token"] not in target.token_hash


def test_sharing_twice_with_same_person(client, share, file_id):
    for params in [share(), share()]:
        response = client.post(f"/files/{file_id}/download", json=params)
        assert response.status_code == 200


@pytest.mark.parametrize("field", ["email", "token", "otp"])
def test_download_with_wrong_value(client, share, file_id, field):
    params = share()
    wrong = {**wrong_otp(params), "email": "eve@example.com", "token": "wrong"}
    params[field] = wrong[field]

    response = client.post(f"/files/{file_id}/download", json=params)
    assert response.status_code == 403


def test_link_only_opens_its_own_file(client, owner, share, file_id):
    params = share()
    other = client.post("/files", files={"file": b"private"}, headers=owner)

    response = client.post(f"/files/{other.json()['id']}/download", json=params)
    assert response.status_code == 403


def test_link_locks_until_a_new_code_is_sent(client, engine, share, file_id, outbox):
    params = share()
    for _ in range(5):
        client.post(f"/files/{file_id}/download", json=wrong_otp(params))
    locked = client.post(f"/files/{file_id}/download", json=params)
    assert locked.status_code == 403

    skip_time(engine, timedelta(minutes=2))
    params["otp"] = get_code(client, outbox, params["token"])
    unlocked = client.post(f"/files/{file_id}/download", json=params)
    assert unlocked.status_code == 200


def test_code_expires(client, engine, share, file_id):
    params = share()
    skip_time(engine, timedelta(minutes=11))

    response = client.post(f"/files/{file_id}/download", json=params)
    assert response.status_code == 403


def test_code_works_only_once(client, engine, share, file_id, outbox):
    params = share()
    url = f"/files/{file_id}/download"
    assert client.post(url, json=params).status_code == 200
    assert client.post(url, json=params).status_code == 403

    too_soon = client.post("/codes", json={"token": params["token"]})
    assert too_soon.status_code == 429

    skip_time(engine, timedelta(minutes=2))
    params["otp"] = get_code(client, outbox, params["token"])
    assert client.post(url, json=params).status_code == 200


def test_code_requested_too_soon(client, share, outbox):
    params = share()
    sent = len(outbox)

    response = client.post("/codes", json={"token": params["token"]})
    assert response.status_code == 429
    assert len(outbox) == sent


def test_code_for_unknown_link(client, outbox):
    response = client.post("/codes", json={"token": "wrong"})
    assert response.status_code == 403
    assert outbox == []


def test_failed_email_saves_no_share(client, engine, owner, file_id, monkeypatch):
    def fail(*_):
        raise MailFailed

    monkeypatch.setattr("services.target.send_mail", fail)
    body = {"email": RECIPIENT}

    response = client.post(f"/files/{file_id}/targets", json=body, headers=owner)
    assert response.status_code == 502
    with Session(engine) as session:
        assert session.exec(select(Target)).all() == []


def test_expired_file(client, engine, share, file_id):
    params = share()
    with Session(engine) as session:
        session.get(File, UUID(file_id)).expires_at = now() - timedelta(hours=1)
        session.commit()

    response = client.post(f"/files/{file_id}/download", json=params)
    assert response.status_code == 410

    code = client.post("/codes", json={"token": params["token"]})
    assert code.status_code == 410

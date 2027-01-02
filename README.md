# Burnbox

A backend for sharing files securely. You upload a file, share it with someone by
email, and they download it with a private link and a one-time code. Files are
encrypted before they are stored, and links stop working after 24 hours by default.

Built with FastAPI, SQLModel and PostgreSQL.

## How it works

1. The owner creates an account, logs in and uploads a file.
2. The owner shares the file with an email address. The recipient gets a link.
3. The recipient asks for a code. A 6-digit code is sent to the same address.
4. The recipient downloads the file with their email, the link's token and the code.

Recipients don't need an account.

This project is the API only. The emailed link points to `ORIGIN_URL/download`, a page
that a frontend has to provide. Without one, use the token from the link in `/docs`.

## Getting started

You need [uv](https://docs.astral.sh/uv/), PostgreSQL and
[Mailpit](https://mailpit.axllent.org), a local inbox that catches emails in
development.

```sh
createdb burnbox
cp .env.example .env
uv sync
```

Fill in `.env`: your PostgreSQL user and password, `MASTER_KEY` and `SECRET_KEY`. Then
start Mailpit in one terminal:

```sh
mailpit
```

And the API in another:

```sh
uv run --env-file .env fastapi dev src/main.py
```

- API docs: http://localhost:8000/docs
- Inbox: http://localhost:8025

The tables are created on startup. To log in from the docs page, click **Authorize** and
enter your email as the username.

## Settings

| Name                          | Default              | Description                                                     |
| ----------------------------- | -------------------- | --------------------------------------------------------------- |
| `DATABASE_URL`                | required             | PostgreSQL connection URL                                       |
| `MASTER_KEY`                  | required             | Encrypts the file keys. Generate with `openssl rand -base64 32` |
| `SECRET_KEY`                  | required             | Signs the login tokens. Generate with `openssl rand -hex 32`    |
| `ALGORITHM`                   | required             | Login token algorithm, such as `HS256`                          |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | required             | How long a login lasts                                          |
| `ORIGIN_URL`                  | required             | Base URL of the links sent by email                             |
| `DEFAULT_EXPIRY_HOURS`        | `24`                 | How long a file can be downloaded                               |
| `MAX_UPLOAD_MB`               | `25`                 | Maximum file size                                               |
| `SMTP_HOST`                   | `localhost`          | Mail server                                                     |
| `SMTP_PORT`                   | `1025`               | Mail server port                                                |
| `MAIL_FROM`                   | `burnbox@localhost`  | Sender of the emails                                            |

> **Keep `MASTER_KEY` safe.** If you lose or change it, the files already stored can't be
> decrypted.

## API

| Method | Path                       | Login | Description                            |
| ------ | -------------------------- | ----- | -------------------------------------- |
| `POST` | `/users`                   | No    | Create an account                      |
| `POST` | `/token`                   | No    | Log in and get a token                 |
| `GET`  | `/users/me`                | Yes   | Show the current user                  |
| `POST` | `/files`                   | Yes   | Upload a file                          |
| `GET`  | `/files/{file_id}`         | Yes   | Show the details of your file          |
| `POST` | `/files/{file_id}/targets` | Yes   | Share your file and email the link     |
| `POST` | `/codes`                   | No    | Email a download code to the recipient |
| `POST` | `/files/{file_id}/download` | No    | Download with email, token and code    |
| `GET`  | `/health`                  | No    | Check that the API is running          |

Routes that need a login expect an `Authorization: Bearer <token>` header. `/token` takes
form data, `/files` takes a multipart form, and the other `POST` routes take JSON.

## Security

- **Files** are encrypted with AES-256-GCM. Each file has its own key, which is stored
  encrypted with `MASTER_KEY`.
- **Passwords and download codes** are hashed with Argon2, and link tokens with SHA-256.
- **Download codes** work once, last 10 minutes and lock after 5 wrong attempts. A new one
  can be requested once a minute.
- **Logins** are blocked for up to 15 minutes after 5 failures from the same address for
  the same email.

### Known limitations

- Failed logins are counted in memory, so the count resets on restart and is separate for
  each server process.
- The size limit is checked after the upload is received. Set a limit in your reverse
  proxy too.
- Emails are sent without authentication or TLS, so only a local mail server is supported
  for now.

## Development

```sh
uv run pytest
uv run ruff check
uv run ruff format
```

The tests use an in-memory SQLite database and never send real emails.

```text
src/
  main.py       app setup
  config.py     settings
  models.py     database tables
  schema.py     request and response shapes
  errors.py     every error, with its status code and message
  routes/       HTTP endpoints
  services/     application logic
tests/
```

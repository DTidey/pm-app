"""Operator commands: admin-bootstrap, sessions-purge and dev-seed -- packet 007.

AC14, AC15, AC16 (AC-16 section 2.7, AT-110, AT-111, SES-01 item 9, LOCAL-01). The tests run
`python -m pm.operator` in-process with the migration (owner) URL of the identity database.
"""

from __future__ import annotations

import asyncio
import json
import logging

import pytest
from fastapi import FastAPI
from sqlalchemy import Engine

import fake_issuer
from fake_issuer import FakeIssuer
from identity_support import Browser, execute, scalar, sign_in, start_login
from pm.auth.sessions import suspend_user
from pm.operator.__main__ import main
from pm.operator.dev_seed import DEV_USERS, DEX_ISSUER, dex_issuer, dex_subject, is_dex_issuer

ISSUER = fake_issuer.ISSUER


@pytest.fixture
def operator_env(
    identity_urls: tuple[str, str], clean_identity: Engine, monkeypatch: pytest.MonkeyPatch
) -> Engine:
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", identity_urls[0])
    monkeypatch.setenv("PM_OIDC_ISSUER", ISSUER)
    monkeypatch.setenv("PM_ENVIRONMENT", "test")
    monkeypatch.setenv("PM_OPERATOR_ACCOUNT", "ops-alice")
    return clean_identity


def _bootstrap(subject: str, issuer: str = ISSUER) -> int:
    return main(["admin-bootstrap", "--issuer", issuer, "--subject", subject])


async def _in_thread(*args: str) -> int:
    # main() runs its own event loop with asyncio.run(), so async tests call it in a thread.
    return await asyncio.to_thread(main, list(args))


def _roles(engine: Engine) -> str:
    return str(
        scalar(
            engine,
            "SELECT coalesce(string_agg(okta_subject || '=' || role || ':' || suspended::text,"
            " ',' ORDER BY okta_subject), '') FROM \"user\"",
        )
    )


def _audit(engine: Engine) -> list[dict[str, object]]:
    rows = scalar(
        engine,
        "SELECT coalesce(json_agg(json_build_object('action', action, 'operator',"
        " operator_account, 'target', target_user_id, 'details', details,"
        " 'has_time', occurred_at IS NOT NULL) ORDER BY occurred_at, id), '[]') FROM admin_audit",
    )
    return list(rows if isinstance(rows, list) else json.loads(rows))


# AC14 (AT-110): the command creates an administrator and writes the audit
def test_bootstrap_creates_administrator(
    operator_env: Engine, capsys: pytest.CaptureFixture[str]
) -> None:
    assert _bootstrap("first-admin") == 0
    assert capsys.readouterr().out == "admin-bootstrap: created\n"
    assert _roles(operator_env) == "first-admin=service_administrator:false"
    (entry,) = _audit(operator_env)
    assert entry["action"] == "admin_bootstrap"
    assert entry["operator"] == "ops-alice"
    assert entry["has_time"] is True
    assert entry["details"] == {"outcome": "created", "issuer": ISSUER, "subject": "first-admin"}
    assert entry["target"] == str(scalar(operator_env, 'SELECT id FROM "user"'))


# AC14 (AT-110): a rerun creates no second profile and changes nothing, but is audited
def test_bootstrap_rerun_changes_nothing(operator_env: Engine) -> None:
    assert _bootstrap("first-admin") == 0
    updated = scalar(operator_env, 'SELECT updated_at FROM "user"')
    assert _bootstrap("first-admin") == 0
    assert _roles(operator_env) == "first-admin=service_administrator:false"
    assert scalar(operator_env, 'SELECT updated_at FROM "user"') == updated
    outcomes = [entry["details"]["outcome"] for entry in _audit(operator_env)]  # type: ignore[index]
    assert outcomes == ["created", "unchanged"]


# AC14: an existing viewer becomes an administrator. No other profile changes.
async def test_bootstrap_promotes_existing_profile(
    operator_env: Engine, browser: Browser, issuer: FakeIssuer
) -> None:
    await sign_in(browser, issuer, "person-a")
    await sign_in(Browser(browser.app), issuer, "person-b")
    assert await _in_thread("admin-bootstrap", "--issuer", ISSUER, "--subject", "person-a") == 0
    assert _roles(operator_env) == (
        "person-a=service_administrator:false,person-b=portfolio_viewer:false"
    )
    assert _audit(operator_env)[0]["details"]["outcome"] == "promoted"  # type: ignore[index]


# AC14 (section 2.7 rule 3, P): another issuer is refused, also with a trailing slash
@pytest.mark.parametrize("other", [ISSUER + "/", "https://other.test.invalid", ""])
def test_bootstrap_refuses_other_issuer(operator_env: Engine, other: str) -> None:
    assert _bootstrap("someone", issuer=other) == 2
    assert _roles(operator_env) == ""
    assert _audit(operator_env) == []


# AC14 (section 2.7 rule 7, P): a suspended profile is refused and stays suspended
def test_bootstrap_refuses_suspended_profile(operator_env: Engine) -> None:
    assert _bootstrap("suspended-admin") == 0
    execute(operator_env, 'UPDATE "user" SET suspended = true')
    assert _bootstrap("suspended-admin") == 1
    assert _roles(operator_env) == "suspended-admin=service_administrator:true"
    assert _audit(operator_env)[-1]["details"]["outcome"] == "refused_suspended"  # type: ignore[index]


# AC14 (AT-111, section 2.7 rule 10): when the last administrator is suspended, a first sign-in
# is still a viewer, and the command restores administrator access for another named person
async def test_bootstrap_recovers_after_last_admin_suspended(
    operator_env: Engine, app: FastAPI, issuer: FakeIssuer
) -> None:
    assert await _in_thread("admin-bootstrap", "--issuer", ISSUER, "--subject", "last-admin") == 0
    admin_id = scalar(operator_env, 'SELECT id FROM "user"')
    async with app.state.engine.begin() as connection:
        await suspend_user(connection, admin_id)
    newcomer = Browser(app)
    assert (await sign_in(newcomer, issuer, "newcomer")).status == 303
    assert (await newcomer.me()).json()["role"] == "portfolio_viewer"
    assert await _in_thread("admin-bootstrap", "--issuer", ISSUER, "--subject", "last-admin") == 1
    assert await _in_thread("admin-bootstrap", "--issuer", ISSUER, "--subject", "rescuer") == 0
    assert _roles(operator_env) == (
        "last-admin=service_administrator:true,newcomer=portfolio_viewer:false,"
        "rescuer=service_administrator:false"
    )


_PROFILE = 'SELECT row_to_json(u) FROM "user" u WHERE okta_subject = :subject'


# Packet 078, AT-110.5 (section 2.7): after a bootstrap, a second person signs in and has a
# profile. A rerun of the command for the administrator changes no column of the second profile,
# and the command creates no third profile.
async def test_at110_5_rerun_keeps_second_profile(
    operator_env: Engine, browser: Browser, issuer: FakeIssuer
) -> None:
    assert await _in_thread("admin-bootstrap", "--issuer", ISSUER, "--subject", "first-admin") == 0
    await sign_in(browser, issuer, "second-person")
    second = scalar(operator_env, _PROFILE, subject="second-person")
    assert second["role"] == "portfolio_viewer"
    assert await _in_thread("admin-bootstrap", "--issuer", ISSUER, "--subject", "first-admin") == 0
    assert scalar(operator_env, _PROFILE, subject="second-person") == second
    assert _roles(operator_env) == (
        "first-admin=service_administrator:false,second-person=portfolio_viewer:false"
    )
    outcomes = [entry["details"]["outcome"] for entry in _audit(operator_env)]  # type: ignore[index]
    assert outcomes == ["created", "unchanged"]


# Packet 078, AT-111.6 (section 2.7): after the recovery run of AT-111.5, the administrator audit
# records the command run: the action, the operator account, the time, the target profile and
# the outcome, after the refused run for the suspended administrator.
async def test_at111_6_audit_records_recovery_run(
    operator_env: Engine, app: FastAPI, issuer: FakeIssuer
) -> None:
    assert await _in_thread("admin-bootstrap", "--issuer", ISSUER, "--subject", "last-admin") == 0
    admin_id = scalar(operator_env, 'SELECT id FROM "user"')
    async with app.state.engine.begin() as connection:
        await suspend_user(connection, admin_id)
    assert (await sign_in(Browser(app), issuer, "rescuer")).status == 303
    assert await _in_thread("admin-bootstrap", "--issuer", ISSUER, "--subject", "last-admin") == 1
    assert await _in_thread("admin-bootstrap", "--issuer", ISSUER, "--subject", "rescuer") == 0
    rescuer_id = scalar(operator_env, "SELECT id FROM \"user\" WHERE okta_subject = 'rescuer'")
    entries = _audit(operator_env)
    assert [entry["details"]["outcome"] for entry in entries] == [  # type: ignore[index]
        "created",
        "refused_suspended",
        "promoted",
    ]
    recovery = entries[-1]
    assert recovery["action"] == "admin_bootstrap"
    assert recovery["operator"] == "ops-alice"
    assert recovery["has_time"] is True
    assert recovery["target"] == str(rescuer_id)
    assert recovery["details"] == {"outcome": "promoted", "issuer": ISSUER, "subject": "rescuer"}


# AC14 (AT-110, AC-01): with no administrator at all, the first person to sign in is a viewer
async def test_first_sign_in_without_admin_is_viewer(
    operator_env: Engine, browser: Browser, issuer: FakeIssuer
) -> None:
    await sign_in(browser, issuer, "very-first")
    assert (await browser.me()).json()["role"] == "portfolio_viewer"


# AC14 (DEC-28.5): the audit entry also goes to the pm.audit logger for the security log
def test_bootstrap_logs_audit_entry(operator_env: Engine, caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level(logging.INFO, logger="pm.audit")
    assert _bootstrap("first-admin") == 0
    (record,) = [r for r in caplog.records if r.name == "pm.audit"]
    entry = json.loads(record.getMessage())
    assert entry["action"] == "admin_bootstrap"
    assert entry["outcome"] == "created"
    assert entry["operator_account"] == "ops-alice"
    assert entry["subject"] == "first-admin"


# AC14: settings errors give exit status 2 and do not print the database password
def test_operator_refuses_missing_settings(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    url = "postgresql+psycopg://ow:secret-pw-91@db.example.invalid:5432/pm?sslmode=require"
    monkeypatch.setenv("PM_MIGRATION_DATABASE_URL", url)
    assert main(["sessions-purge"]) == 2
    output = capsys.readouterr()
    assert "oidc_issuer" in output.err
    assert "secret-pw-91" not in output.err + output.out


# AC15 (SES-01 item 9): sessions-purge deletes every session and login request
async def test_sessions_purge(
    operator_env: Engine, app: FastAPI, issuer: FakeIssuer, capsys: pytest.CaptureFixture[str]
) -> None:
    first, second = Browser(app), Browser(app)
    await sign_in(first, issuer, "a")
    await sign_in(second, issuer, "b")
    await start_login(Browser(app))
    capsys.readouterr()
    assert await _in_thread("sessions-purge") == 0
    assert capsys.readouterr().out == ("sessions-purge: deleted 2 sessions and 1 login requests\n")
    assert scalar(operator_env, "SELECT count(*) FROM session") == 0
    assert scalar(operator_env, "SELECT count(*) FROM login_request") == 0
    assert (await first.me()).status == 401
    assert (await second.me()).status == 401
    # Profiles stay. Users sign in again.
    assert scalar(operator_env, 'SELECT count(*) FROM "user"') == 2


@pytest.fixture
def dev_env(operator_env: Engine, monkeypatch: pytest.MonkeyPatch) -> Engine:
    monkeypatch.setenv("PM_ENVIRONMENT", "development")
    monkeypatch.setenv("PM_OIDC_ISSUER", DEX_ISSUER)
    return operator_env


# AC16 (LOCAL-01): dev-seed maps the synthetic users to roles by (issuer, subject)
def test_dev_seed_roles(dev_env: Engine, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["dev-seed"]) == 0
    rows = scalar(
        dev_env,
        "SELECT string_agg(okta_issuer || ' ' || okta_subject || ' ' || role, ',' ORDER BY"
        ' role, okta_subject) FROM "user"',
    )
    expected = sorted((role.value, dex_subject(user_id)) for user_id, role in DEV_USERS.values())
    assert rows == ",".join(f"{DEX_ISSUER} {subject} {role}" for role, subject in expected)
    assert scalar(dev_env, 'SELECT count(*) FROM "user" WHERE email IS NOT NULL') == 0
    assert "dev-seed: admin: created" in capsys.readouterr().out


# AC16: a rerun changes no profile
def test_dev_seed_rerun(dev_env: Engine, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["dev-seed"]) == 0
    before = _roles(dev_env)
    capsys.readouterr()
    assert main(["dev-seed"]) == 0
    assert _roles(dev_env) == before
    assert capsys.readouterr().out == (
        "dev-seed: admin: unchanged\ndev-seed: owner: unchanged\n"
        "dev-seed: contributor: unchanged\ndev-seed: viewer: unchanged\n"
        "dev-seed: fixture: unchanged\ndev-seed: demo: unchanged\n"
    )


_FIXTURE_STATE = (
    "SELECT json_build_object("
    "'teams', (SELECT json_agg(json_build_array(name, retired) ORDER BY name) FROM team),"
    "'members', (SELECT count(*) FROM team_membership),"
    "'projects', (SELECT json_agg(json_build_array(name, display_number) ORDER BY name)"
    " FROM project),"
    "'grants', (SELECT count(*) FROM project_access_grant),"
    "'sequence', (SELECT last_value FROM project_display_number_seq))"
)


# Packet 008 AC13: dev-seed writes the access fixture for the Dex users, found by (issuer,
# subject). A rerun changes nothing and takes no display number.
def test_dev_seed_fixture(dev_env: Engine, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["dev-seed"]) == 0
    output = capsys.readouterr().out
    assert "dev-seed: fixture: created 3 teams and 6 projects" in output
    # Packet 012 AC15: the demo fixture follows, with one more team grant.
    assert "dev-seed: demo: created 3 projects and 13 tasks" in output
    before = scalar(dev_env, _FIXTURE_STATE)
    assert [team[0] for team in before["teams"]] == ["Data", "Legacy", "Platform"]
    assert (len(before["projects"]), before["members"], before["grants"]) == (9, 4, 5)
    owners = scalar(
        dev_env,
        "SELECT string_agg(DISTINCT u.okta_subject, ',') FROM project p JOIN \"user\" u"
        " ON u.id = p.owner_id WHERE u.okta_issuer = :issuer",
        issuer=DEX_ISSUER,
    )
    assert set(owners.split(",")) == {
        dex_subject(DEV_USERS[name][0]) for name in ("owner", "admin", "contributor")
    }
    assert main(["dev-seed"]) == 0
    assert scalar(dev_env, _FIXTURE_STATE) == before


# Packet 015 AC3: the issuer forms that dev-seed refuses. Each differs from the Dex issuer form
# https://pm.localhost:<port>/dex in one part only. The operator settings already refuse the
# first group (exit status 2). dev-seed itself refuses the second group (exit status 1).
INVALID_ISSUER_SETTINGS = {
    "http": "http://pm.localhost:8443/dex",
    "query": "https://pm.localhost:8443/dex?x=1",
    "user-information": "https://user@pm.localhost:8443/dex",
    "port-0": "https://pm.localhost:0/dex",
    "port-too-high": "https://pm.localhost:65536/dex",
}
NOT_DEX_ISSUERS = {
    "other-host": "https://pm.example.org:8443/dex",
    "other-path": "https://pm.localhost:8443/dex2",
    "trailing-slash": "https://pm.localhost:8443/dex/",
    "no-port": "https://pm.localhost/dex",
    "leading-zero": "https://pm.localhost:08443/dex",
    "upper-case-host": "https://PM.localhost:8443/dex",
    "sub-domain": "https://a.pm.localhost:8443/dex",
}
REFUSED_DEX_ISSUERS = {**INVALID_ISSUER_SETTINGS, **NOT_DEX_ISSUERS}


# AC16: dev-seed refuses outside development, and with another issuer. Packet 015 AC3: also
# with every near miss of the Dex issuer form.
@pytest.mark.parametrize(
    ("environment", "issuer_value", "status"),
    [
        ("test", DEX_ISSUER, 1),
        ("development", ISSUER, 1),
        *(("development", issuer, 1) for issuer in NOT_DEX_ISSUERS.values()),
        *(("development", issuer, 2) for issuer in INVALID_ISSUER_SETTINGS.values()),
    ],
    ids=["not-development", "other-issuer", *NOT_DEX_ISSUERS, *INVALID_ISSUER_SETTINGS],
)
def test_dev_seed_refused(
    operator_env: Engine,
    monkeypatch: pytest.MonkeyPatch,
    environment: str,
    issuer_value: str,
    status: int,
) -> None:
    monkeypatch.setenv("PM_ENVIRONMENT", environment)
    monkeypatch.setenv("PM_OIDC_ISSUER", issuer_value)
    assert main(["dev-seed"]) == status
    assert _roles(operator_env) == ""


# Packet 015 AC3: the Dex issuer of the default port and of a custom port (PM_DEV_HTTPS_PORT)
def test_is_dex_issuer() -> None:
    assert DEX_ISSUER == dex_issuer(8443) == "https://pm.localhost:8443/dex"
    for port in (1, 18443, 65535):
        assert is_dex_issuer(dex_issuer(port)), port
    assert not any(is_dex_issuer(issuer) for issuer in REFUSED_DEX_ISSUERS.values())
    assert not is_dex_issuer(ISSUER)
    assert not is_dex_issuer("https://pm.localhost:port/dex")


# Packet 015 AC3: with a custom port, dev-seed maps the synthetic users under that issuer, and
# the fixtures find them by (issuer, subject)
def test_dev_seed_custom_port_issuer(
    operator_env: Engine, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    issuer = dex_issuer(18443)
    monkeypatch.setenv("PM_ENVIRONMENT", "development")
    monkeypatch.setenv("PM_OIDC_ISSUER", issuer)
    assert main(["dev-seed"]) == 0
    output = capsys.readouterr().out
    assert "dev-seed: fixture: created 3 teams and 6 projects" in output
    assert "dev-seed: demo: created 3 projects and 13 tasks" in output
    issuers = scalar(operator_env, "SELECT string_agg(DISTINCT okta_issuer, ',') FROM \"user\"")
    assert issuers == issuer
    assert scalar(operator_env, 'SELECT count(*) FROM "user"') == len(DEV_USERS)


PUBLIC_ORIGIN = "https://demo.example.org"


# Packet 066 AC6 (DEC-51): with PM_DEV_PUBLIC_ORIGIN, dev-seed maps the synthetic users under the
# public Dex issuer, and the fixtures find them by (issuer, subject)
def test_dev_seed_accepts_public_issuer(
    operator_env: Engine, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("PM_ENVIRONMENT", "development")
    monkeypatch.setenv("PM_DEV_PUBLIC_ORIGIN", PUBLIC_ORIGIN)
    monkeypatch.setenv("PM_OIDC_ISSUER", f"{PUBLIC_ORIGIN}/dex")
    assert main(["dev-seed"]) == 0
    assert "dev-seed: fixture: created 3 teams and 6 projects" in capsys.readouterr().out
    issuers = scalar(operator_env, "SELECT string_agg(DISTINCT okta_issuer, ',') FROM \"user\"")
    assert issuers == f"{PUBLIC_ORIGIN}/dex"
    assert scalar(operator_env, 'SELECT count(*) FROM "user"') == len(DEV_USERS)


# Packet 066 AC6: dev-seed refuses the public issuer without the setting or with another
# origin (status 1), and the settings refuse the variable outside development (status 2)
@pytest.mark.parametrize(
    ("environment", "origin", "issuer_value", "status"),
    [
        ("development", "", f"{PUBLIC_ORIGIN}/dex", 1),
        ("development", "https://other.example.org", f"{PUBLIC_ORIGIN}/dex", 1),
        ("development", PUBLIC_ORIGIN, "https://other.example.org/dex", 1),
        ("development", PUBLIC_ORIGIN, f"{PUBLIC_ORIGIN}/dex/", 1),
        ("test", PUBLIC_ORIGIN, f"{PUBLIC_ORIGIN}/dex", 2),
        ("development", "https://demo.example.org:8443", "https://demo.example.org:8443/dex", 2),
    ],
    ids=["unset", "other-origin", "other-issuer", "issuer-slash", "test", "origin-port"],
)
def test_dev_seed_refuses_other_public_issuer(
    operator_env: Engine,
    monkeypatch: pytest.MonkeyPatch,
    environment: str,
    origin: str,
    issuer_value: str,
    status: int,
) -> None:
    monkeypatch.setenv("PM_ENVIRONMENT", environment)
    monkeypatch.setenv("PM_DEV_PUBLIC_ORIGIN", origin)
    monkeypatch.setenv("PM_OIDC_ISSUER", issuer_value)
    assert main(["dev-seed"]) == status
    assert _roles(operator_env) == ""


# AC16: the Dex subject encoding (protobuf, base64url without padding)
def test_dex_subject_encoding() -> None:
    assert dex_subject("00000000-0000-4000-8000-000000000001") == (
        "CiQwMDAwMDAwMC0wMDAwLTQwMDAtODAwMC0wMDAwMDAwMDAwMDESBWxvY2Fs"
    )

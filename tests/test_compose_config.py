"""Compose stack configuration -- packet 003-local-stack (AC4-AC8), packet 011 (AC1-AC3),
packet 015 (AC1).

The tests read the output of `docker compose config` for each profile. Each check is a function
that returns a list of problems, so the adversarial tests can run it on a changed model.
"""

from __future__ import annotations

import copy
import json
import os
import re
from collections.abc import Callable
from pathlib import Path

import pytest
from container_support import COMPOSE_FILE, compose_environment, require_compose_cli, run

from pm.config import IdentitySettings, MigrationSettings, OperatorSettings, RuntimeSettings

RUNTIME_URL = "postgresql+psycopg://rt:placeholder@db.example.invalid:5432/pm?sslmode=verify-full"
MIGRATION_URL = "postgresql+psycopg://ow:placeholder@db.example.invalid:5432/pm?sslmode=verify-full"
# Packet 011: the host path of the database root certificate. Compose needs no file for `config`.
CA_FILE = "/home/developer/.config/pm-app/db-ca.crt"
URLS = {
    "PM_DATABASE_URL": RUNTIME_URL,
    "PM_MIGRATION_DATABASE_URL": MIGRATION_URL,
    "PM_DATABASE_CA_FILE": CA_FILE,
}
PROFILES = {
    "": set(),
    # Packet 104: the job worker runs in both stacks.
    "prod": {"proxy", "api", "worker"},
    "dev": {"dex", "api-dev", "web-dev", "proxy-dev", "worker"},
    "migrate": {"migrate"},
    "operator": {"operator"},
}
API_SERVICES = ("api", "api-dev")
# Packet 007: the operator commands use the migration role and the configured issuer.
OPERATOR_ENVIRONMENT = {
    "PM_MIGRATION_DATABASE_URL",
    "PM_OIDC_ISSUER",
    "PM_ENVIRONMENT",
    "PM_OPERATOR_ACCOUNT",
}
ONE_OFF_SERVICES = {"migrate", "operator"}
PROXY_FOR_API = {"api": "proxy", "api-dev": "proxy-dev"}
# Packet 011: exactly the services that connect to the database get the CA file.
DATABASE_SERVICES = {"api", "api-dev", "migrate", "operator", "worker"}
# Packet 104: the worker runs as the runtime role, like the API.
RUNTIME_SERVICES = ("api", "api-dev", "worker")
# An external image: registry path, a version tag of at least major.minor (so not `latest` and
# not a moving major tag such as `v2`) and a sha256 digest.
PINNED_IMAGE = re.compile(
    r"^[a-z0-9./-]+:v?[0-9]+\.[0-9]+([.-][A-Za-z0-9._-]+)?@sha256:[0-9a-f]{64}$"
)
BUILT_IMAGE = re.compile(r"^pm-app(-[a-z-]+)?:(?!latest$)[A-Za-z0-9._-]+$")
DATABASE_WORDS = re.compile(r"postgres|mysql|mariadb|mongo|redis|timescale|(^|[-_/])db($|[-_:])")
DATABASE_PORTS = {"5432", "3306", "27017", "6379"}
DEX_WORDS = re.compile(r"dex", re.IGNORECASE)


def _env_file(tmp_path: Path, **values: str) -> Path:
    path = tmp_path / "dev.env"
    path.write_text("".join(f"{name}={value}\n" for name, value in values.items()), "utf-8")
    return path


def _compose(env_file: Path, profile: str, *args: str):
    command = ["docker", "compose", "-f", str(COMPOSE_FILE), "--env-file", str(env_file)]
    if profile:
        command += ["--profile", profile]
    return run([*command, "config", *args], check=False, env=compose_environment())


@pytest.fixture(scope="module")
def models(tmp_path_factory: pytest.TempPathFactory) -> dict[str, dict]:
    require_compose_cli(os.environ)
    env_file = _env_file(tmp_path_factory.mktemp("compose"), **URLS)
    result = {}
    for profile in PROFILES:
        output = _compose(env_file, profile, "--format", "json")
        assert output.returncode == 0, output.stderr
        result[profile] = json.loads(output.stdout)
    return result


def _services(model: dict) -> dict[str, dict]:
    return model.get("services") or {}


def profile_problems(models: dict[str, dict]) -> list[str]:
    problems = []
    for profile, expected in PROFILES.items():
        found = set(_services(models[profile]))
        if found != expected:
            problems.append(f"profile {profile or '(none)'}: {sorted(found)}")
    return problems


def database_problems(model: dict) -> list[str]:
    problems = []
    for name, service in _services(model).items():
        if DATABASE_WORDS.search(name) or DATABASE_WORDS.search(service.get("image", "")):
            problems.append(f"{name}: database service or image")
        for port in service.get("ports") or []:
            if str(port.get("target")) in DATABASE_PORTS or port.get("published") in DATABASE_PORTS:
                problems.append(f"{name}: database port {port}")
    return problems


def dex_problems(profile: str, model: dict) -> list[str]:
    """Dex only in `dev`. Other profiles do not name Dex or its configuration at all."""
    if profile == "dev":
        return [] if "dex" in _services(model) else ["dev: no dex service"]
    text = json.dumps(_services(model))
    return [f"{profile or '(none)'}: refers to Dex"] if DEX_WORDS.search(text) else []


def image_problems(model: dict) -> list[str]:
    problems = []
    for name, service in _services(model).items():
        image = service.get("image", "")
        if "build" in service:
            if not BUILT_IMAGE.fullmatch(image):
                problems.append(f"{name}: built image tag {image!r}")
            if service["build"].get("dockerfile") != "Dockerfile":
                problems.append(f"{name}: not built from the repository Dockerfile")
        elif not PINNED_IMAGE.fullmatch(image):
            problems.append(f"{name}: image not pinned by tag and digest: {image!r}")
    return problems


def api_problems(model: dict) -> list[str]:
    problems = []
    services = _services(model)
    for name, service in services.items():
        environment = service.get("environment") or {}
        if name in RUNTIME_SERVICES:
            if "PM_MIGRATION_DATABASE_URL" in environment:
                problems.append(f"{name}: has the migration URL")
            if environment.get("PM_DATABASE_URL") != RUNTIME_URL:
                problems.append(f"{name}: runtime URL missing")
            if service.get("ports"):
                problems.append(f"{name}: publishes a port")
        elif name == "migrate":
            if set(environment) != {"PM_MIGRATION_DATABASE_URL", "PM_RUNTIME_DATABASE_ROLE"}:
                problems.append(f"migrate: environment {sorted(environment)}")
        elif name == "operator":
            if set(environment) != OPERATOR_ENVIRONMENT:
                problems.append(f"operator: environment {sorted(environment)}")
        elif any(key.endswith("DATABASE_URL") for key in environment):
            problems.append(f"{name}: has a database URL")
    if "api" in services and (services["api"].get("deploy") or {}).get("replicas") != 1:
        problems.append("api: not exactly one replica")
    return problems


def _address(service: dict) -> str | None:
    return ((service.get("networks") or {}).get("pm") or {}).get("ipv4_address")


def forwarded_problems(model: dict) -> list[str]:
    problems = []
    services = _services(model)
    for api, proxy in PROXY_FOR_API.items():
        if api not in services:
            continue
        trusted = services[api]["environment"].get("PM_FORWARDED_ALLOW_IPS")
        if proxy not in services or trusted != _address(services[proxy]):
            problems.append(f"{api}: trusts {trusted!r}, not its proxy address")
    return problems


def restart_user_problems(model: dict) -> list[str]:
    problems = []
    for name, service in _services(model).items():
        expected = "no" if name in ONE_OFF_SERVICES else "unless-stopped"
        if service.get("restart") != expected:
            problems.append(f"{name}: restart {service.get('restart')!r}")
        user = str(service.get("user", ""))
        if not re.fullmatch(r"[1-9][0-9]*:[1-9][0-9]*", user):
            problems.append(f"{name}: user {user!r} is not a fixed non-root UID:GID")
    return problems


def database_ca_problems(model: dict, ca_file: str = CA_FILE) -> list[str]:
    """Packet 011: one read-only bind of the CA file at the same absolute path, on exactly the
    services that connect to the database. Compose must not create a missing host path."""
    expected = {
        "type": "bind",
        "source": ca_file,
        "target": ca_file,
        "read_only": True,
        "bind": {"create_host_path": False},
    }
    problems = [] if ca_file.startswith("/") else [f"CA file {ca_file!r} is not absolute"]
    for name, service in _services(model).items():
        mounts = [
            volume
            for volume in service.get("volumes") or []
            if ca_file in (volume.get("source"), volume.get("target"))
        ]
        environment = service.get("environment") or {}
        if name not in DATABASE_SERVICES:
            if mounts:
                problems.append(f"{name}: has the database CA file, but no database")
            if any(key.endswith("DATABASE_URL") for key in environment):
                problems.append(f"{name}: connects to the database, but is not in the CA set")
        elif mounts != [expected]:
            problems.append(f"{name}: database CA mount {mounts}")
    return problems


ALL_MODEL_CHECKS = [database_problems, image_problems, api_problems, restart_user_problems]
ALL_MODEL_CHECKS += [forwarded_problems, database_ca_problems]


# AC4: each profile has exactly its services. No profile selects no service.
def test_services_per_profile(models: dict[str, dict]) -> None:
    assert profile_problems(models) == []


# AC5 (DEC-31.5): no database image, service or port in any profile
@pytest.mark.parametrize("profile", list(PROFILES), ids=lambda p: p or "none")
def test_no_database_anywhere(models: dict[str, dict], profile: str) -> None:
    assert database_problems(models[profile]) == []


# AC5 (LOCAL-01): Dex only in `dev`. `prod` and `migrate` do not refer to Dex or its config.
@pytest.mark.parametrize("profile", list(PROFILES), ids=lambda p: p or "none")
def test_dex_only_in_dev(models: dict[str, dict], profile: str) -> None:
    assert dex_problems(profile, models[profile]) == []


# AC6 (DEC-11): pulled images pinned by tag and digest. Built images never use `latest`.
@pytest.mark.parametrize("profile", list(PROFILES), ids=lambda p: p or "none")
def test_images_pinned(models: dict[str, dict], profile: str) -> None:
    assert image_problems(models[profile]) == []


# AC7 (OI-12, DEC-28.6): only `migrate` gets the migration URL. `api` has one replica.
@pytest.mark.parametrize("profile", list(PROFILES), ids=lambda p: p or "none")
def test_api_environment(models: dict[str, dict], profile: str) -> None:
    assert api_problems(models[profile]) == []
    if profile == "prod":
        assert set(models[profile]["services"]["api"]["environment"]) == {
            "PM_DATABASE_URL",
            "PM_ENVIRONMENT",
            "PM_FORWARDED_ALLOW_IPS",
            "PM_OIDC_ISSUER",
            "PM_OIDC_CLIENT_ID",
            "PM_OIDC_CLIENT_SECRET",
            "PM_OIDC_REDIRECT_URI",
            "PM_SESSION_IDLE_SECONDS",
            "PM_SESSION_ABSOLUTE_SECONDS",
            "PM_COMMENTS_ENABLED",  # packet 077: the comments deploy step
        }
        assert models[profile]["services"]["api"]["environment"]["PM_ENVIRONMENT"] == "production"
        assert models[profile]["services"]["api"]["command"] == ["api"]
    if profile == "dev":
        assert models[profile]["services"]["api-dev"]["environment"]["PM_ENVIRONMENT"] == (
            "development"
        )
        assert models[profile]["services"]["api-dev"]["command"] == ["api-dev"]


# AC7 (ARCHITECTURE.md 4.1): each API trusts the forwarded headers from its proxy address only
@pytest.mark.parametrize("profile", ["prod", "dev"])
def test_forwarded_ips_match_proxy(models: dict[str, dict], profile: str) -> None:
    assert forwarded_problems(models[profile]) == []


# AC8: restart policies and fixed non-root users on every service
@pytest.mark.parametrize("profile", list(PROFILES), ids=lambda p: p or "none")
def test_restart_and_user(models: dict[str, dict], profile: str) -> None:
    assert restart_user_problems(models[profile]) == []


# AC10: the dev proxy publishes on loopback only, the prod proxy on 443. Nothing else publishes.
def test_published_ports(models: dict[str, dict]) -> None:
    published = {
        (profile, name): [(p.get("host_ip", ""), p["published"], p["target"]) for p in ports]
        for profile, model in models.items()
        for name, service in _services(model).items()
        if (ports := service.get("ports"))
    }
    assert published == {
        ("prod", "proxy"): [("", "443", 8443)],
        ("dev", "proxy-dev"): [("127.0.0.1", "8443", 8443)],
    }


# AC10: the dev proxy carries the issuer host name, and Dex gets the repository config read-only
def test_dev_issuer_host_and_dex_config(models: dict[str, dict]) -> None:
    services = models["dev"]["services"]
    assert services["proxy-dev"]["networks"]["pm"]["aliases"] == ["pm.localhost"]
    (volume,) = services["dex"]["volumes"]
    assert volume["source"].endswith("deploy/dex/config.dev.yaml")
    assert volume["target"] == "/etc/dex/config.yaml" and volume["read_only"] is True
    for name in ("api-dev", "web-dev"):
        assert all(v["read_only"] for v in services[name]["volumes"]), name
    for volume in services["proxy-dev"]["volumes"]:
        assert volume["source"].endswith((".dev-certs/cert.pem", ".dev-certs/key.pem"))
        assert volume["bind"]["create_host_path"] is False


# AC8: a missing database URL stops Compose with a message that names the variable
@pytest.mark.parametrize(
    ("missing", "present"),
    [
        ("PM_DATABASE_URL", {"PM_MIGRATION_DATABASE_URL": MIGRATION_URL}),
        ("PM_MIGRATION_DATABASE_URL", {"PM_DATABASE_URL": RUNTIME_URL}),
    ],
)
@pytest.mark.parametrize("profile", ["prod", "dev", "migrate", "operator"])
def test_missing_url_fails(tmp_path: Path, missing: str, present: dict, profile: str) -> None:
    require_compose_cli(os.environ)
    output = _compose(_env_file(tmp_path, PM_DATABASE_CA_FILE=CA_FILE, **present), profile)
    assert output.returncode != 0
    assert f"required variable {missing} is missing a value" in output.stderr
    assert "~/.config/pm-app/dev.env" in output.stderr


# AC8 adversarial: an empty URL counts as missing. Compose never uses a default credential.
def test_adversarial_empty_url_fails(tmp_path: Path) -> None:
    require_compose_cli(os.environ)
    env_file = _env_file(tmp_path, **{**URLS, "PM_DATABASE_URL": ""})
    output = _compose(env_file, "prod")
    assert output.returncode != 0
    assert "required variable PM_DATABASE_URL is missing a value" in output.stderr


# AC7, AC8: the compose file holds no credential and no default for a database URL
def test_compose_file_has_no_default_url() -> None:
    text = COMPOSE_FILE.read_text(encoding="utf-8")
    assert "postgresql" not in text
    assert re.findall(r"\$\{(PM_[A-Z_]*DATABASE_URL)([^}]{0,2})", text) == [
        ("PM_DATABASE_URL", ":?"),
        ("PM_MIGRATION_DATABASE_URL", ":?"),
        ("PM_MIGRATION_DATABASE_URL", ":?"),  # packet 007: the operator service
    ]


def _add_dex_to_prod(models: dict[str, dict]) -> dict[str, dict]:
    models["prod"]["services"]["dex"] = copy.deepcopy(models["dev"]["services"]["dex"])
    return models


def _give_api_migration_url(models: dict[str, dict]) -> dict[str, dict]:
    models["prod"]["services"]["api"]["environment"]["PM_MIGRATION_DATABASE_URL"] = MIGRATION_URL
    return models


def _strip_dex_digest(models: dict[str, dict]) -> dict[str, dict]:
    dex = models["dev"]["services"]["dex"]
    dex["image"] = dex["image"].split("@", 1)[0]
    return models


def _dex_major_tag(models: dict[str, dict]) -> dict[str, dict]:
    dex = models["dev"]["services"]["dex"]
    dex["image"] = re.sub(r":v[0-9.]+@", ":v2@", dex["image"])
    return models


def _latest_built_tag(models: dict[str, dict]) -> dict[str, dict]:
    models["prod"]["services"]["api"]["image"] = "pm-app:latest"
    return models


def _add_database_service(models: dict[str, dict]) -> dict[str, dict]:
    models["dev"]["services"]["db"] = {"image": "postgres:17", "restart": "unless-stopped"}
    return models


def _publish_database_port(models: dict[str, dict]) -> dict[str, dict]:
    models["prod"]["services"]["api"]["ports"] = [{"target": 5432, "published": "5432"}]
    return models


def _root_user(models: dict[str, dict]) -> dict[str, dict]:
    models["dev"]["services"]["web-dev"]["user"] = "0:0"
    return models


def _no_restart(models: dict[str, dict]) -> dict[str, dict]:
    del models["prod"]["services"]["proxy"]["restart"]
    return models


def _trust_everyone(models: dict[str, dict]) -> dict[str, dict]:
    models["prod"]["services"]["api"]["environment"]["PM_FORWARDED_ALLOW_IPS"] = "*"
    return models


def _two_api_replicas(models: dict[str, dict]) -> dict[str, dict]:
    models["prod"]["services"]["api"]["deploy"]["replicas"] = 2
    return models


def _dex_config_in_prod_proxy(models: dict[str, dict]) -> dict[str, dict]:
    proxy = models["prod"]["services"]["proxy"]
    proxy["volumes"].append({"type": "bind", "source": "/x/deploy/dex/config.dev.yaml"})
    return models


def _ca_mount(models: dict[str, dict], profile: str, service: str) -> dict:
    (mount,) = [
        v for v in models[profile]["services"][service]["volumes"] if v["source"] == CA_FILE
    ]
    return mount


def _ca_dropped_from_migrate(models: dict[str, dict]) -> dict[str, dict]:
    models["migrate"]["services"]["migrate"]["volumes"] = []
    return models


def _ca_dropped_from_api_dev(models: dict[str, dict]) -> dict[str, dict]:
    volumes = models["dev"]["services"]["api-dev"]["volumes"]
    volumes.remove(_ca_mount(models, "dev", "api-dev"))
    return models


def _ca_added_to_dex(models: dict[str, dict]) -> dict[str, dict]:
    mount = copy.deepcopy(_ca_mount(models, "dev", "api-dev"))
    models["dev"]["services"]["dex"]["volumes"].append(mount)
    return models


def _ca_added_to_proxy_dev(models: dict[str, dict]) -> dict[str, dict]:
    mount = copy.deepcopy(_ca_mount(models, "dev", "api-dev"))
    models["dev"]["services"]["proxy-dev"]["volumes"].append(mount)
    return models


def _ca_added_to_web_dev(models: dict[str, dict]) -> dict[str, dict]:
    mount = copy.deepcopy(_ca_mount(models, "dev", "api-dev"))
    models["dev"]["services"]["web-dev"]["volumes"].append(mount)
    return models


def _database_service_without_ca(models: dict[str, dict]) -> dict[str, dict]:
    worker = copy.deepcopy(models["prod"]["services"]["api"])
    worker["volumes"] = []
    models["prod"]["services"]["worker"] = worker
    return models


def _ca_read_only_removed(models: dict[str, dict]) -> dict[str, dict]:
    del _ca_mount(models, "operator", "operator")["read_only"]
    return models


def _ca_writable(models: dict[str, dict]) -> dict[str, dict]:
    _ca_mount(models, "prod", "api")["read_only"] = False
    return models


def _ca_creates_host_path(models: dict[str, dict]) -> dict[str, dict]:
    _ca_mount(models, "migrate", "migrate")["bind"]["create_host_path"] = True
    return models


def _ca_other_target(models: dict[str, dict]) -> dict[str, dict]:
    _ca_mount(models, "dev", "api-dev")["target"] = "/etc/pm-app/db-ca.crt"
    return models


def _ca_mounted_twice(models: dict[str, dict]) -> dict[str, dict]:
    mount = copy.deepcopy(_ca_mount(models, "operator", "operator"))
    models["operator"]["services"]["operator"]["volumes"].append(mount)
    return models


MUTATIONS: list[Callable[[dict[str, dict]], dict[str, dict]]] = [
    _add_dex_to_prod,
    _give_api_migration_url,
    _strip_dex_digest,
    _dex_major_tag,
    _latest_built_tag,
    _add_database_service,
    _publish_database_port,
    _root_user,
    _no_restart,
    _trust_everyone,
    _two_api_replicas,
    _dex_config_in_prod_proxy,
]
# Packet 011: the database CA mount
CA_MUTATIONS: list[Callable[[dict[str, dict]], dict[str, dict]]] = [
    _ca_dropped_from_migrate,
    _ca_dropped_from_api_dev,
    _ca_added_to_dex,
    _ca_added_to_proxy_dev,
    _ca_added_to_web_dev,
    _database_service_without_ca,
    _ca_read_only_removed,
    _ca_writable,
    _ca_creates_host_path,
    _ca_other_target,
    _ca_mounted_twice,
]
MUTATIONS += CA_MUTATIONS


def all_problems(models: dict[str, dict]) -> list[str]:
    problems = profile_problems(models)
    for profile, model in models.items():
        problems += dex_problems(profile, model)
        for check in ALL_MODEL_CHECKS:
            problems += check(model)
    return problems


# AC4-AC8 adversarial: each changed model fails at least one check. The real model fails none.
@pytest.mark.parametrize("mutate", MUTATIONS, ids=lambda m: m.__name__.lstrip("_"))
def test_adversarial_changed_model_detected(
    models: dict[str, dict], mutate: Callable[[dict[str, dict]], dict[str, dict]]
) -> None:
    assert all_problems(models) == []
    assert all_problems(mutate(copy.deepcopy(models))) != []


POLLUTED_SHELL = {
    "PM_DATABASE_URL": "postgresql+psycopg://shell:shell@shell.invalid:5432/x?sslmode=require",
    "PM_MIGRATION_DATABASE_URL": "postgresql+psycopg://shell:shell@shell.invalid:5432/x",
    "PM_COMPOSE_NETWORK_PREFIX": "10.99.99",
    "COMPOSE_PROFILES": "dev,prod,migrate",
    "COMPOSE_FILE": "/nonexistent/compose.yaml",
    "COMPOSE_PROJECT_NAME": "polluted",
    "PM_DATABASE_CA_FILE": "/shell/ca.crt",
}


# AC4-AC8: the child environment keeps the Docker settings and drops PM_* and COMPOSE_*
def test_compose_environment_is_clean() -> None:
    shell = {**POLLUTED_SHELL, "PATH": "/usr/bin", "HOME": "/home/x", "CI": "true"}
    shell |= {"DOCKER_HOST": "unix:///d.sock", "DOCKER_CONTEXT": "c", "SECRET_TOKEN": "x"}
    assert compose_environment(shell) == {
        "PATH": "/usr/bin",
        "HOME": "/home/x",
        "CI": "true",
        "DOCKER_HOST": "unix:///d.sock",
        "DOCKER_CONTEXT": "c",
    }


# AC4-AC8 adversarial: exported PM_* and COMPOSE_* values in the shell do not change the result
@pytest.mark.parametrize("profile", list(PROFILES), ids=lambda p: p or "none")
def test_adversarial_shell_variables_ignored(
    models: dict[str, dict], monkeypatch: pytest.MonkeyPatch, tmp_path: Path, profile: str
) -> None:
    for name, value in POLLUTED_SHELL.items():
        monkeypatch.setenv(name, value)
    output = _compose(_env_file(tmp_path, **URLS), profile, "--format", "json")
    assert output.returncode == 0, output.stderr
    assert json.loads(output.stdout) == models[profile]


# AC8 adversarial: an exported URL in the shell does not hide a URL missing from the env file
def test_adversarial_shell_url_does_not_fill_missing(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    require_compose_cli(os.environ)
    for name, value in POLLUTED_SHELL.items():
        monkeypatch.setenv(name, value)
    env_file = _env_file(
        tmp_path, PM_MIGRATION_DATABASE_URL=MIGRATION_URL, PM_DATABASE_CA_FILE=CA_FILE
    )
    output = _compose(env_file, "prod")
    assert output.returncode != 0
    assert "required variable PM_DATABASE_URL is missing a value" in output.stderr


DEX_VALUES = {
    "PM_IDENTITY_MODE": "development",
    "PM_OIDC_ISSUER": "https://pm.localhost:8443/dex",
    "PM_OIDC_CLIENT_ID": "pm-app-dev",
    "PM_OIDC_CLIENT_SECRET": "dev-only-client-secret",
    "PM_OIDC_REDIRECT_URI": "https://pm.localhost:8443/auth/callback",
    "PM_OIDC_CA_FILE": "/etc/pm-app/dev-ca.pem",
}


# Packet 007 AC17: api-dev gets the Dex values and the read-only mkcert root certificate
def test_api_dev_identity(models: dict[str, dict]) -> None:
    service = models["dev"]["services"]["api-dev"]
    environment = service["environment"]
    assert {name: environment.get(name) for name in DEX_VALUES} == DEX_VALUES
    (ca,) = [v for v in service["volumes"] if v["target"] == "/etc/pm-app/dev-ca.pem"]
    assert ca["source"].endswith(".dev-certs/rootCA.pem")
    assert ca["read_only"] is True
    assert ca["bind"]["create_host_path"] is False


# Packet 007 AC17: the production API gets the identity settings from the environment only.
# With no values they are empty, and the LOCAL-01 checks stop the API.
def test_prod_api_identity_from_environment(models: dict[str, dict]) -> None:
    environment = models["prod"]["services"]["api"]["environment"]
    for name in ("PM_OIDC_ISSUER", "PM_OIDC_CLIENT_ID", "PM_OIDC_CLIENT_SECRET"):
        assert environment[name] == "", name
    assert "PM_IDENTITY_MODE" not in environment
    assert "PM_OIDC_CA_FILE" not in environment
    assert "dev-only" not in COMPOSE_FILE.read_text(encoding="utf-8").split("# ---- dev ----")[0]


# Packet 007 AC17: the operator service has no default command, the app image and no ports
def test_operator_service(models: dict[str, dict]) -> None:
    service = models["operator"]["services"]["operator"]
    assert "command" not in service or service["command"] is None
    assert service["environment"]["PM_ENVIRONMENT"] == "production"
    assert service["environment"]["PM_MIGRATION_DATABASE_URL"] == MIGRATION_URL
    assert service["image"] == models["prod"]["services"]["api"]["image"]
    assert not service.get("ports")


def _render(tmp_path: Path, profile: str, **extra: str) -> dict:
    env_file = _env_file(tmp_path, **{**URLS, **extra})
    output = _compose(env_file, profile, "--format", "json")
    assert output.returncode == 0, output.stderr
    return json.loads(output.stdout)["services"]


# Packet 015: the services that get the port of the local origin as a variable
PORT_SERVICES = {"dex", "proxy-dev"}


# Packet 015 AC1: a custom PM_DEV_HTTPS_PORT changes the published port, the container port, the
# issuer and the redirect URI, and nothing else. The default model holds 8443 only there.
def test_dev_https_port_custom(models: dict[str, dict], tmp_path: Path) -> None:
    custom = _render(tmp_path, "dev", PM_DEV_HTTPS_PORT="18443")
    default = models["dev"]["services"]
    assert json.dumps(default).replace("8443", "18443") == json.dumps(custom)
    assert [(p["host_ip"], p["published"], p["target"]) for p in custom["proxy-dev"]["ports"]] == [
        ("127.0.0.1", "18443", 18443)
    ]
    api = custom["api-dev"]["environment"]
    assert api["PM_OIDC_ISSUER"] == "https://pm.localhost:18443/dex"
    assert api["PM_OIDC_REDIRECT_URI"] == "https://pm.localhost:18443/auth/callback"
    for name in PORT_SERVICES:
        assert custom[name]["environment"]["PM_DEV_HTTPS_PORT"] == "18443", name


# Packet 015 AC1: only Dex and the development proxy get the variable, with the default 8443.
# No other profile names it.
@pytest.mark.parametrize("profile", list(PROFILES), ids=lambda p: p or "none")
def test_dev_https_port_only_in_dev(models: dict[str, dict], profile: str) -> None:
    services = _services(models[profile])
    found = {
        name: service["environment"]["PM_DEV_HTTPS_PORT"]
        for name, service in services.items()
        if "PM_DEV_HTTPS_PORT" in (service.get("environment") or {})
    }
    assert found == ({name: "8443" for name in PORT_SERVICES} if profile == "dev" else {})


# Packet 015 AC1: the long port syntax resolves to exactly the entry of the former short syntax
# "127.0.0.1:8443:8443", so the default model does not change
def test_dev_https_port_long_syntax(models: dict[str, dict]) -> None:
    (port,) = models["dev"]["services"]["proxy-dev"]["ports"]
    assert port == {
        "mode": "ingress",
        "host_ip": "127.0.0.1",
        "target": 8443,
        "published": "8443",
        "protocol": "tcp",
    }
    text = COMPOSE_FILE.read_text(encoding="utf-8")
    assert "- target: ${PM_DEV_HTTPS_PORT:-8443}" in text
    assert '"127.0.0.1:${PM_DEV_HTTPS_PORT' not in text


# Packet 015 AC1 adversarial: a value that is not one port stops Compose, so no other text reaches
# the Nginx template or the Dex configuration. Review round 2: the short syntax accepted a range
# and published two ports, with the issuer https://pm.localhost:18443-18444/dex.
@pytest.mark.parametrize(
    "value",
    [
        "abc",
        "8443; include /etc/passwd",
        "8443 ssl",
        "84 43",
        "8443/udp",
        "18443-18444",
        "18443:18443",
        "127.0.0.1:18443",
        "-1",
    ],
)
def test_adversarial_dev_https_port_not_a_port(tmp_path: Path, value: str) -> None:
    require_compose_cli(os.environ)
    env_file = _env_file(tmp_path, **URLS, PM_DEV_HTTPS_PORT=f"'{value}'")
    output = _compose(env_file, "dev", "--format", "json")
    assert output.returncode != 0, value


# Packet 066 (DEC-51): the variables of the public origin, and the services that get them
PUBLIC_ORIGIN = "https://demo.example.org"
PUBLIC_HOST = "demo.example.org"
PUBLIC_VARIABLES = {
    "dex": {"PM_DEV_PUBLIC_ORIGIN"},
    "api-dev": {"PM_DEV_PUBLIC_ORIGIN"},
    "proxy-dev": {"PM_DEV_PUBLIC_ORIGIN", "PM_DEV_PUBLIC_HOST"},
}


def _public_values(services: dict[str, dict]) -> dict[str, dict[str, str]]:
    return {
        name: {k: v for k, v in (s.get("environment") or {}).items() if k.startswith("PM_DEV_PUB")}
        for name, s in services.items()
        if any(k.startswith("PM_DEV_PUB") for k in s.get("environment") or {})
    }


# Packet 066 AC8: without the variables, the dev model is the model of main plus the new empty
# variables. The issuer, the callback, the alias and the loopback address do not change.
def test_dev_public_origin_unset(models: dict[str, dict]) -> None:
    services = models["dev"]["services"]
    assert _public_values(services) == {
        name: dict.fromkeys(names, "") for name, names in PUBLIC_VARIABLES.items()
    }
    environment = services["api-dev"]["environment"]
    assert {name: environment.get(name) for name in DEX_VALUES} == DEX_VALUES
    assert services["proxy-dev"]["networks"]["pm"]["aliases"] == ["pm.localhost"]
    assert services["proxy-dev"]["ports"][0]["host_ip"] == "127.0.0.1"


# Packet 066 AC8: with the variables, api-dev gets the public issuer and callback, the proxy gets
# the alias of the public host and the bind address, and nothing else changes
def test_dev_public_origin_set(models: dict[str, dict], tmp_path: Path) -> None:
    custom = _render(
        tmp_path,
        "dev",
        PM_DEV_PUBLIC_ORIGIN=PUBLIC_ORIGIN,
        PM_DEV_PUBLIC_HOST=PUBLIC_HOST,
        PM_DEV_BIND_ADDRESS="192.0.2.10",
    )
    api = custom["api-dev"]["environment"]
    assert api["PM_OIDC_ISSUER"] == f"{PUBLIC_ORIGIN}/dex"
    assert api["PM_OIDC_REDIRECT_URI"] == f"{PUBLIC_ORIGIN}/auth/callback"
    assert custom["proxy-dev"]["networks"]["pm"]["aliases"] == ["pm.localhost", PUBLIC_HOST]
    (port,) = custom["proxy-dev"]["ports"]
    assert (port["host_ip"], port["published"], port["target"]) == ("192.0.2.10", "8443", 8443)
    expected = {
        name: {k: (PUBLIC_HOST if k.endswith("HOST") else PUBLIC_ORIGIN) for k in names}
        for name, names in PUBLIC_VARIABLES.items()
    }
    assert _public_values(custom) == expected
    default = json.loads(json.dumps(models["dev"]["services"]))
    for name, values in expected.items():
        default[name]["environment"].update(values)
    default["api-dev"]["environment"].update(
        PM_OIDC_ISSUER=api["PM_OIDC_ISSUER"], PM_OIDC_REDIRECT_URI=api["PM_OIDC_REDIRECT_URI"]
    )
    default["proxy-dev"]["networks"]["pm"]["aliases"].append(PUBLIC_HOST)
    default["proxy-dev"]["ports"][0]["host_ip"] = "192.0.2.10"
    assert default == custom


# Packet 066 AC8: no other profile names the new variables
@pytest.mark.parametrize("profile", list(PROFILES), ids=lambda p: p or "none")
def test_dev_public_variables_only_in_dev(models: dict[str, dict], profile: str) -> None:
    found = _public_values(_services(models[profile]))
    assert set(found) == (set(PUBLIC_VARIABLES) if profile == "dev" else set())


# Packet 066 AC8 adversarial: Compose refuses a bind address that is not an IP address, so no
# other text reaches the port binding
@pytest.mark.parametrize(
    "value", ["localhost", "demo.example.org", "192.0.2.10 x", "192.0.2.10:8443", "*"]
)
def test_adversarial_dev_bind_address_not_an_ip(tmp_path: Path, value: str) -> None:
    require_compose_cli(os.environ)
    env_file = _env_file(tmp_path, **URLS, PM_DEV_BIND_ADDRESS=f"'{value}'")
    output = _compose(env_file, "dev", "--format", "json")
    assert output.returncode != 0, value


# Round 2, AC27 (finding 8): api and api-dev get the session limits, with the DEC-09 defaults
def test_session_limits_forwarded(models: dict[str, dict], tmp_path: Path) -> None:
    for profile, name in (("prod", "api"), ("dev", "api-dev")):
        environment = models[profile]["services"][name]["environment"]
        assert environment["PM_SESSION_IDLE_SECONDS"] == "1800", name
        assert environment["PM_SESSION_ABSOLUTE_SECONDS"] == "28800", name
        custom = _render(
            tmp_path, profile, PM_SESSION_IDLE_SECONDS="600", PM_SESSION_ABSOLUTE_SECONDS="3600"
        )[name]["environment"]
        assert (custom["PM_SESSION_IDLE_SECONDS"], custom["PM_SESSION_ABSOLUTE_SECONDS"]) == (
            "600",
            "3600",
        )


# Round 2, AC26 (finding 7): migrate gets the optional runtime role. Unset gives an empty value,
# which the settings and revision 0002 read as "not set".
def test_runtime_role_forwarded_to_migrate(models: dict[str, dict], tmp_path: Path) -> None:
    environment = models["migrate"]["services"]["migrate"]["environment"]
    assert environment["PM_RUNTIME_DATABASE_ROLE"] == ""
    custom = _render(tmp_path, "migrate", PM_RUNTIME_DATABASE_ROLE="pm_runtime")
    assert custom["migrate"]["environment"]["PM_RUNTIME_DATABASE_ROLE"] == "pm_runtime"


# Which settings classes each service runs, and the settings that a service leaves out on
# purpose. A new setting must be forwarded or listed here with a reason.
SERVICE_SETTINGS = {
    "api": (RuntimeSettings, IdentitySettings),
    "api-dev": (RuntimeSettings, IdentitySettings),
    "migrate": (MigrationSettings,),
    "operator": (OperatorSettings,),
}
NOT_FORWARDED = {
    "api": {
        "PM_DATABASE_TLS_DISABLED_FOR_TESTS": "test only. Production refuses it",
        "PM_IDENTITY_MODE": "production uses the default okta",
        "PM_OIDC_CA_FILE": "development identity mode only",
        "PM_DEV_PUBLIC_ORIGIN": "development only (DEC-51). Production refuses it",
    },
    "api-dev": {"PM_DATABASE_TLS_DISABLED_FOR_TESTS": "test only"},
    "migrate": {
        "PM_ENVIRONMENT": "the default production keeps TLS required",
        "PM_DATABASE_TLS_DISABLED_FOR_TESTS": "test only",
    },
    "operator": {
        "PM_DATABASE_TLS_DISABLED_FOR_TESTS": "test only",
        "PM_RUNTIME_DATABASE_ROLE": "only Alembic uses it",
        "PM_DEV_PUBLIC_ORIGIN": "dev-seed only, with -e. A forwarded value stops the commands"
        " that run with the default production environment (packet 066)",
    },
}
# Variables that the entry point reads, not the settings classes.
ENTRYPOINT_VARIABLES = {"PM_FORWARDED_ALLOW_IPS"}


def setting_names(*classes: type) -> set[str]:
    return {f"PM_{name.upper()}" for cls in classes for name in cls.model_fields}


# Round 2, general check: every setting that a service runs is forwarded or left out on purpose,
# and no service gets a PM_ variable that its code does not read
@pytest.mark.parametrize("service", list(SERVICE_SETTINGS))
def test_service_environment_matches_settings(models: dict[str, dict], service: str) -> None:
    profile = {"api": "prod", "api-dev": "dev", "migrate": "migrate", "operator": "operator"}
    environment = set(models[profile[service]]["services"][service]["environment"])
    names = setting_names(*SERVICE_SETTINGS[service])
    assert names - environment == set(NOT_FORWARDED[service]), service
    assert environment - names <= ENTRYPOINT_VARIABLES, service


# Round 2, general check: .env.example and the README table name every setting
def test_documents_name_every_setting() -> None:
    names = setting_names(RuntimeSettings, IdentitySettings, MigrationSettings, OperatorSettings)
    example = {
        line.split("=", 1)[0]
        for line in Path(".env.example").read_text(encoding="utf-8").splitlines()
        if line and not line.startswith("#")
    }
    assert example == names
    readme = Path("README.md").read_text(encoding="utf-8")
    table = readme.split("## Run the application", 1)[1].split("\n## ", 1)[0]
    for name in names:
        assert f"`{name}`" in table, name


# Packet 011 AC1: exactly api, api-dev, migrate and operator get the CA file, read-only, at the
# same absolute path as on the host, and Compose does not create a missing host path
@pytest.mark.parametrize("profile", list(PROFILES), ids=lambda p: p or "none")
def test_database_ca_mount(models: dict[str, dict], profile: str) -> None:
    assert database_ca_problems(models[profile]) == []


def test_database_ca_services_are_exact(models: dict[str, dict]) -> None:
    with_ca = {
        name
        for model in models.values()
        for name, service in _services(model).items()
        if any(v.get("source") == CA_FILE for v in service.get("volumes") or [])
    }
    assert with_ca == DATABASE_SERVICES


# Packet 011 AC2: an unset or empty CA file stops every Compose command, for every profile,
# with a message that names the variable and the env file
@pytest.mark.parametrize("value", [None, ""], ids=["unset", "empty"])
@pytest.mark.parametrize("profile", list(PROFILES), ids=lambda p: p or "none")
def test_missing_ca_file_fails(tmp_path: Path, profile: str, value: str | None) -> None:
    require_compose_cli(os.environ)
    values = {name: url for name, url in URLS.items() if name != "PM_DATABASE_CA_FILE"}
    if value is not None:
        values["PM_DATABASE_CA_FILE"] = value
    output = _compose(_env_file(tmp_path, **values), profile)
    assert output.returncode != 0
    assert "required variable PM_DATABASE_CA_FILE is missing a value" in output.stderr
    assert "~/.config/pm-app/dev.env" in output.stderr


# Packet 011 AC3: the Compose file sets no TLS mode, no libpq variable and no default CA file.
# The URLs from the env file keep their sslmode, for example verify-full.
def test_compose_file_keeps_tls_settings_in_the_urls(models: dict[str, dict]) -> None:
    lines = COMPOSE_FILE.read_text(encoding="utf-8").splitlines()
    text = "\n".join(line for line in lines if not line.lstrip().startswith("#"))
    for word in ("sslmode", "sslrootcert", "PGSSL", "PGSERVICE", "PGHOST"):
        assert word not in text, word
    assert re.findall(r"\$\{PM_DATABASE_CA_FILE([^}]{0,2})", text) == [":?", ":?"]
    for model in models.values():
        for service in _services(model).values():
            for name, value in (service.get("environment") or {}).items():
                assert not name.startswith("PG"), name
                if name.endswith("DATABASE_URL"):
                    assert value in (RUNTIME_URL, MIGRATION_URL), value


# Packet 011 AC1 adversarial: a relative or `~` path gives a target that differs from the host
# path, and the check refuses it. The README asks for an absolute path.
@pytest.mark.parametrize("value", ["relative/db-ca.crt", "~/db-ca.crt"])
def test_adversarial_relative_ca_file_detected(tmp_path: Path, value: str) -> None:
    require_compose_cli(os.environ)
    services = _render(tmp_path, "migrate", PM_DATABASE_CA_FILE=value)
    assert database_ca_problems({"services": services}, value) != []


# Packet 011 AC3 adversarial: a URL with a weaker sslmode in the env file reaches the services
# unchanged. Compose adds nothing, and the settings still refuse a URL without TLS.
def test_adversarial_url_passes_unchanged(tmp_path: Path) -> None:
    require_compose_cli(os.environ)
    weak = RUNTIME_URL.replace("verify-full", "disable")
    services = _render(tmp_path, "prod", PM_DATABASE_URL=weak)
    assert services["api"]["environment"]["PM_DATABASE_URL"] == weak


# Packet 011 AC1 adversarial: each CA mutation fails the CA check itself, not only another check
@pytest.mark.parametrize("mutate", CA_MUTATIONS, ids=lambda m: m.__name__.lstrip("_"))
def test_adversarial_ca_mount_change_detected(
    models: dict[str, dict], mutate: Callable[[dict[str, dict]], dict[str, dict]]
) -> None:
    def ca_problems(changed: dict[str, dict]) -> list[str]:
        return [problem for model in changed.values() for problem in database_ca_problems(model)]

    assert ca_problems(models) == []
    assert ca_problems(mutate(copy.deepcopy(models))) != []


# Packet 104 AC8 (ARCHITECTURE.md 12.1): one worker on the application image in `prod` and `dev`.
# It runs the `worker` command with the runtime URL only, publishes no port and depends on no
# service. No service depends on it, so the API starts and answers `/readyz` without it.
def test_worker_service(models: dict[str, dict]) -> None:
    for profile in ("prod", "dev"):
        services = models[profile]["services"]
        worker = services["worker"]
        assert worker["command"] == ["worker"]
        assert worker["image"] == models["prod"]["services"]["api"]["image"]
        assert worker["build"]["target"] == "app"
        assert worker["environment"] == {"PM_DATABASE_URL": RUNTIME_URL}
        assert worker["healthcheck"] == {"disable": True}
        assert not worker.get("ports") and not worker.get("depends_on")
        assert (worker.get("deploy") or {}).get("replicas", 1) == 1
        assert all(
            "worker" not in (service.get("depends_on") or {}) for service in services.values()
        )


def _migration_url_in_worker(models: dict[str, dict]) -> dict[str, dict]:
    models["prod"]["services"]["worker"]["environment"]["PM_MIGRATION_DATABASE_URL"] = MIGRATION_URL
    return models


# Packet 104 AC8 adversarial: the model checks catch a worker with the migration URL
def test_adversarial_worker_with_migration_url_detected(models: dict[str, dict]) -> None:
    changed = _migration_url_in_worker(copy.deepcopy(models))
    assert api_problems(changed["prod"]) == ["worker: has the migration URL"]

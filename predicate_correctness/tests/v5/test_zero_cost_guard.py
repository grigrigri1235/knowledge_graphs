"""Prove the $0 guard in conftest.py blocks each paid or networked path.

No call leaves the machine: the audit hook fires before any syscall.
These pass whether or not openai, anthropic, litellm or azure.identity are installed.
"""

from __future__ import annotations

import importlib
import os
import socket
import subprocess
import sys
import types
import urllib.request

import pytest

from v5.paid_gate import PaidCallRefused

# Every refusal in this file is on purpose. Keep them out of the footer.
pytestmark = pytest.mark.usefixtures("drop_deliberate_refusals")


def _last(gate):
    return gate.refused()[-1]


def test_connect_to_public_ip_refused(paid_gate):
    paid_gate.reset_counter()
    before = paid_gate.count()
    with pytest.raises(PaidCallRefused):
        socket.create_connection(("8.8.8.8", 443), timeout=1)
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        with pytest.raises(PaidCallRefused):
            s.connect(("1.1.1.1", 80))
        with pytest.raises(PaidCallRefused):
            s.connect_ex(("1.1.1.1", 80))
    assert paid_gate.count() >= before + 3
    assert _last(paid_gate).path == "socket"


def test_dns_lookup_of_public_name_refused(paid_gate):
    with pytest.raises(PaidCallRefused):
        socket.getaddrinfo("api.openai.com", 443)
    with pytest.raises(PaidCallRefused):
        socket.gethostbyname("example.com")


def test_loopback_tcp_connect_also_refused(paid_gate):
    # A local proxy or Managed Identity sidecar on loopback could forward out.
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        with pytest.raises(PaidCallRefused):
            s.connect(("127.0.0.1", 9))


def test_unix_sockets_still_work():
    a, b = socket.socketpair()
    try:
        a.sendall(b"x")
        assert b.recv(1) == b"x"
    finally:
        a.close()
        b.close()


def test_imds_refused_as_imds(paid_gate):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        with pytest.raises(PaidCallRefused):
            s.connect(("169.254.169.254", 80))
    assert _last(paid_gate).path == "imds"
    url = "http://169.254.169.254/metadata/identity/oauth2/token?resource=https://ai.azure.com"
    with pytest.raises(PaidCallRefused):
        urllib.request.urlopen(url, timeout=1)
    assert _last(paid_gate).path == "imds"


def test_key_and_identity_env_vars_cleared():
    names = (
        "OPENAI_API_KEY", "OPENAI_BASE_URL", "AZURE_OPENAI_API_KEY", "AZURE_OPENAI_ENDPOINT",
        "ANTHROPIC_API_KEY", "LITELLM_API_KEY", "MSI_ENDPOINT", "MSI_SECRET",
        "IDENTITY_ENDPOINT", "IDENTITY_HEADER", "AZURE_CLIENT_ID", "AZURE_CLIENT_SECRET",
        "AZURE_TENANT_ID", "HTTPS_PROXY", "HTTP_PROXY", "https_proxy", "http_proxy",
    )
    for n in names:
        assert not os.environ.get(n), n
    for n in os.environ:
        up = n.upper()
        assert not up.endswith("_API_KEY"), n
        assert not up.startswith(("OPENAI_", "AZURE_", "ANTHROPIC_", "MSI_", "IDENTITY_")), n
    assert os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] == "True"


def test_openai_clients_refused(paid_gate):
    openai = pytest.importorskip("openai")

    for name in ("OpenAI", "AsyncOpenAI", "AzureOpenAI", "AsyncAzureOpenAI"):
        cls = getattr(openai, name)
        with pytest.raises(PaidCallRefused):
            cls(api_key="sk-test", **({"api_version": "2024-06-01", "azure_endpoint": "https://x.invalid"}
                                      if "Azure" in name else {}))
        assert _last(paid_gate).path == "client"


def test_anthropic_client_refused(paid_gate):
    anthropic = pytest.importorskip("anthropic")

    for name in ("Anthropic", "AsyncAnthropic"):
        with pytest.raises(PaidCallRefused):
            getattr(anthropic, name)(api_key="sk-test")


def test_litellm_completion_refused(paid_gate):
    litellm = pytest.importorskip("litellm")

    for name in ("completion", "acompletion", "responses", "text_completion"):
        with pytest.raises(PaidCallRefused):
            getattr(litellm, name)(model="gpt-4o", messages=[{"role": "user", "content": "hi"}])
        assert _last(paid_gate).path == "litellm"


def test_azure_identity_refused(paid_gate):
    ident = pytest.importorskip("azure.identity")
    for name in ("ManagedIdentityCredential", "DefaultAzureCredential"):
        with pytest.raises(PaidCallRefused):
            getattr(ident, name)()
    with pytest.raises(PaidCallRefused):
        ident.ManagedIdentityCredential.get_token(object(), "https://ai.azure.com/.default")


def test_vendor_llm_module_import_refused(paid_gate):
    fake = types.ModuleType("repro_runtime")
    fake.__path__ = []
    sys.modules["repro_runtime"] = fake
    try:
        with pytest.raises(PaidCallRefused):
            importlib.import_module("repro_runtime.calls")
        assert _last(paid_gate).path == "tgr_judge"
    finally:
        sys.modules.pop("repro_runtime", None)
        sys.modules.pop("repro_runtime.calls", None)


def test_user_sim_patched_on_real_load(paid_gate, tmp_path):
    pkg = tmp_path / "tau_bench" / "envs"
    pkg.mkdir(parents=True)
    (tmp_path / "tau_bench" / "__init__.py").write_text("")
    (pkg / "__init__.py").write_text("")
    (pkg / "user.py").write_text("def completion(**kw):\n    return 'PAID'\n")
    sys.path.insert(0, str(tmp_path))
    try:
        user = importlib.import_module("tau_bench.envs.user")
        with pytest.raises(PaidCallRefused):
            user.completion(model="gpt-4o", messages=[])
        assert _last(paid_gate).path == "user_sim"
    finally:
        sys.path.remove(str(tmp_path))
        for m in ("tau_bench.envs.user", "tau_bench.envs", "tau_bench"):
            sys.modules.pop(m, None)


def test_network_tool_spawn_refused(paid_gate):
    with pytest.raises(PaidCallRefused):
        subprocess.run(["curl", "-s", "https://example.com"], check=False)
    with pytest.raises(PaidCallRefused):
        subprocess.run("echo hi; curl https://example.com", shell=True, check=False)


def test_llm_cache_read_refused(paid_gate, tmp_path):
    with pytest.raises(PaidCallRefused):
        open(tmp_path / "_llmcache" / "k.json")
    assert _last(paid_gate).path == "forbidden_read"


def test_reset_counter_keeps_guard_on(paid_gate):
    paid_gate.reset_counter()
    assert paid_gate.count() == 0
    with pytest.raises(PaidCallRefused):
        socket.getaddrinfo("example.com", 80)
    assert paid_gate.count() == 1


def test_install_is_idempotent(paid_gate):
    from v5 import paid_gate as mod

    assert mod.install() is paid_gate


def test_deliberate_fixture_keeps_earlier_leak(paid_gate, request):
    """A refusal recorded before a deliberate-refusal test must stay in the footer count."""
    from v5 import paid_gate as mod

    fixture_fn = request._fixturemanager.getfixturedefs("drop_deliberate_refusals", request.node)[-1].func

    with pytest.raises(PaidCallRefused):
        mod.refuse("fake earlier leak")
    with_leak = paid_gate.refused()
    assert with_leak[-1].detail == "fake earlier leak"

    # Run one deliberate-refusal test body under its own copy of the fixture.
    inner = fixture_fn()
    next(inner)
    paid_gate.reset_counter()
    with pytest.raises(PaidCallRefused):
        mod.refuse("deliberate")
    with pytest.raises(StopIteration):
        next(inner)

    # The earlier leak is back, the deliberate refusal is gone.
    assert paid_gate.refused() == with_leak
    # The module-wide fixture on this test then drops the fake leak itself.

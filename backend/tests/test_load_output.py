import importlib.util
from pathlib import Path
import pytest

path = Path(__file__).resolve().parents[2] / "scripts/load_output.py"
spec = importlib.util.spec_from_file_location("load_output", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


@pytest.mark.parametrize("route", ["/invitations/{token}", "/invitations/{token}/join", "/join/{token}"])
def test_network_diagnostic_redacts_invitation_without_hiding_error(route):
    token = "A" * 43
    text = 'WARN Request Failed: Post "https://localhost:8443/api/v1' + route.format(token=token) + '": EOF\n'
    safe = module.redact_load_output(text)
    assert token not in safe
    assert safe == text.replace(token, "<TOKEN_REDACTED>")
    assert "EOF" in safe and "Request Failed" in safe


def test_session_cookie_is_redacted_and_latency_diagnostic_preserved():
    token = "b" * 42 + "_"
    text = f"session={token}; Secure\np(95)=1.02s\nexit_code=99\n"
    assert module.redact_load_output(text) == "session=<TOKEN_REDACTED>; Secure\np(95)=1.02s\nexit_code=99\n"


def test_nonsecret_output_including_digest_is_unchanged():
    text = "http_reqs=340 p(95)=43.91ms errors=0\nsha256:" + "c" * 64 + "\n"
    assert module.redact_load_output(text) == text


def test_failed_tool_stream_redacts_both_channels_and_preserves_exit_code(capsys):
    import sys

    token = "D" * 43
    command = [sys.executable, "-c", "import sys; print('stdout token='+'D'*43); print('Request Failed /invitations/'+'D'*43+'/join: EOF',file=sys.stderr); sys.exit(7)"]
    code = module.run_load_command(command)
    output = capsys.readouterr().out
    assert code == 7
    assert token not in output
    assert output.count("<TOKEN_REDACTED>") == 2
    assert "stdout token=" in output and "Request Failed" in output and "EOF" in output

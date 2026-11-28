"""Tests for skills/_shared/check_quotes.py. No real network: a local http.server serves the pages."""
import socket
import sys
import subprocess
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SHARED = REPO_ROOT / "skills" / "_shared"
sys.path.insert(0, str(SHARED))

import check_quotes  # noqa: E402
import state_dir as state_dir_mod  # noqa: E402
from check_quotes import (  # noqa: E402
    FetchError,
    check_file,
    load_marks,
    parse_quotes,
    read_result,
    result_path,
)


class Site:
    def __init__(self):
        self.pages = {}
        self.hits = []
        self.sleep_paths = {}
        self.redirects = {}
        site = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                site.hits.append(self.path)
                if self.path in site.sleep_paths:
                    time.sleep(site.sleep_paths[self.path])
                if self.path in site.redirects:
                    self.send_response(302)
                    self.send_header("Location", site.redirects[self.path])
                    self.end_headers()
                    return
                body = site.pages.get(self.path)
                if body is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                data = body.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                try:
                    self.wfile.write(data)
                except OSError:
                    pass

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.server.daemon_threads = True
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def url(self, path="/p"):
        return "http://127.0.0.1:%d%s" % (self.server.server_address[1], path)

    def close(self):
        self.server.shutdown()
        self.server.server_close()


@pytest.fixture
def site(monkeypatch):
    monkeypatch.setattr(check_quotes, "ALLOW_PRIVATE_HOSTS", True)
    s = Site()
    yield s
    s.close()


def write(tmp_path, body, name="research.md", newline="\n"):
    p = tmp_path / name
    p.write_bytes(body.replace("\n", newline).encode("utf-8"))
    return p


def run(tmp_path, site, page, quote, **kw):
    site.pages["/p"] = page
    f = write(tmp_path, '- "%s" — %s\n' % (quote, site.url("/p")))
    return check_file(f, state_dir=tmp_path / "state", **kw)


def test_quote_on_page_is_found(tmp_path, site):
    r = run(tmp_path, site, "<p>The work is the point.</p>", "the work is the point")
    assert r.found == 1
    assert r.problems == []


def test_quote_split_by_em_tags_and_entities_is_found(tmp_path, site):
    r = run(tmp_path, site, "<p>it&rsquo;s <em>the</em> work</p>", "it's the work")
    assert r.found == 1
    assert r.problems == []


def test_ellipsis_in_quote_is_a_gap(tmp_path, site):
    r = run(tmp_path, site, "<p>first part and many words between last part</p>", "first part ... last part")
    assert r.found == 1
    r2 = run(tmp_path, site, "<p>last part then first part</p>", "first part … last part")
    assert r2.found == 0


def test_quote_not_on_page_is_a_problem_naming_line_and_url(tmp_path, site):
    r = run(tmp_path, site, "<p>nothing here</p>", "made up words")
    assert r.found == 0
    assert len(r.missed) == 1
    assert r.missed[0].reason == "not on page"
    assert len(r.problems) == 1
    assert "line 1" in r.problems[0]
    assert site.url("/p") in r.problems[0]


def test_marked_miss_is_not_a_problem(tmp_path, site):
    site.pages["/p"] = "<p>nothing here</p>"
    f = write(tmp_path, '- "made up words" — %s\n' % site.url("/p"))
    write(tmp_path, '- "Made up words": transcript at 41:10\n', name="research.quote-marks.md")
    r = check_file(f, state_dir=tmp_path / "state")
    assert r.marked == 1
    assert r.found == 0
    assert r.problems == []


def test_timeout_is_a_miss_with_reason_timeout(tmp_path, site, monkeypatch):
    monkeypatch.setattr(check_quotes, "TIMEOUT", 0.5)
    site.pages["/slow"] = "<p>words</p>"
    site.sleep_paths["/slow"] = 3
    f = write(tmp_path, '- "words" — %s\n' % site.url("/slow"))
    r = check_file(f, state_dir=tmp_path / "state")
    assert r.missed[0].reason == "timeout"
    assert r.problems


def test_404_is_a_miss_with_reason_404(tmp_path, site):
    f = write(tmp_path, '- "words" — %s\n' % site.url("/nope"))
    r = check_file(f, state_dir=tmp_path / "state")
    assert r.missed[0].reason == "404"
    assert r.no_network is False


def test_file_url_is_refused(tmp_path):
    f = write(tmp_path, '- "words" — file:///etc/hosts\n')
    r = check_file(f, state_dir=tmp_path / "state")
    assert r.found == 0
    assert any("only http and https" in p for p in r.problems)


def test_quote_without_url_is_a_problem(tmp_path):
    f = write(tmp_path, '- "words with no source"\n')
    quotes = parse_quotes(f.read_text(encoding="utf-8"))
    assert quotes[0].url is None
    r = check_file(f, state_dir=tmp_path / "state")
    assert len(r.problems) == 1
    assert "line 1" in r.problems[0]


def test_two_quotes_one_url_fetch_once(tmp_path, site):
    site.pages["/p"] = "<p>alpha beta gamma</p>"
    f = write(tmp_path, '- "alpha" — %s\n- "gamma" — %s\n' % (site.url("/p"), site.url("/p")))
    r = check_file(f, state_dir=tmp_path / "state")
    assert r.found == 2
    assert len(site.hits) == 1


def test_url_fragment_and_slash_share_one_fetch(tmp_path, site):
    site.pages["/p"] = "<p>alpha beta gamma</p>"
    site.pages["/p/"] = "<p>alpha beta gamma</p>"
    u = site.url("/p")
    f = write(tmp_path, '- "alpha" — %s\n- "beta" — %s/\n- "gamma" — %s#x\n' % (u, u, u))
    r = check_file(f, state_dir=tmp_path / "state")
    assert r.found == 3
    assert len(site.hits) == 1


def test_every_fetch_failing_the_same_way_exits_2(tmp_path):
    def boom(url):
        raise FetchError("network unreachable", connection=True)

    f = write(tmp_path, '- "a b" — https://a.example/x\n- "c d" — https://b.example/y\n')
    r = check_file(f, fetch=boom, state_dir=tmp_path / "state")
    assert r.no_network is True
    assert read_result(f, tmp_path / "state") is None  # failure is not saved
    assert not (tmp_path / "state" / "quote-checks").exists() or not list((tmp_path / "state" / "quote-checks").iterdir())


def _fail_with(reason, connection):
    def f(url):
        raise FetchError(reason, connection=connection)
    return f


def test_one_url_timing_out_is_a_miss_not_no_network(tmp_path):
    f = write(tmp_path, '- "a b" — https://a.example/x\n')
    r = check_file(f, fetch=_fail_with("timeout", False), state_dir=tmp_path / "state")
    assert r.no_network is False
    assert r.missed[0].reason == "timeout"
    assert _cli_main_code(f, tmp_path, _fail_with("timeout", False)) == 1


def test_every_url_timing_out_is_exit_1(tmp_path):
    f = write(tmp_path, '- "a b" — https://a.example/x\n- "c d" — https://b.example/y\n')
    fetch = _fail_with("timeout", False)
    assert check_file(f, fetch=fetch, state_dir=tmp_path / "state").no_network is False
    assert _cli_main_code(f, tmp_path, fetch) == 1


def test_one_dns_failure_host_is_exit_1(tmp_path):
    f = write(tmp_path, '- "a b" — https://a.example/x\n- "c d" — https://a.example/y\n')
    fetch = _fail_with("network error: gaierror", True)
    assert check_file(f, fetch=fetch, state_dir=tmp_path / "state").no_network is False
    assert _cli_main_code(f, tmp_path, fetch) == 1


def test_two_hosts_failing_dns_is_exit_2_with_problems_line(tmp_path, capsys):
    f = write(tmp_path, '- "a b" — https://a.example/x\n- "c d" — https://b.example/y\n')
    fetch = _fail_with("network error: gaierror", True)
    assert _cli_main_code(f, tmp_path, fetch) == 2
    out = capsys.readouterr().out.splitlines()
    assert "could not be checked from this machine" in out[0]
    assert out[-2] == "Problems: 1"
    assert out[-1].startswith("  - ")


def _cli_main_code(f, tmp_path, fetch):
    import os
    old = os.environ.get("ALIGNED_CHECK_STATE_DIR")
    os.environ["ALIGNED_CHECK_STATE_DIR"] = str(tmp_path / "pd")
    orig = check_quotes.fetch_url
    check_quotes.fetch_url = fetch  # main() looks fetch_url up at call time
    try:
        return check_quotes.main(["check_quotes.py", str(f)])
    finally:
        check_quotes.fetch_url = orig
        if old is None:
            del os.environ["ALIGNED_CHECK_STATE_DIR"]
        else:
            os.environ["ALIGNED_CHECK_STATE_DIR"] = old


def test_usage_error_ends_with_problems_line(capsys):
    assert check_quotes.main(["check_quotes.py"]) == 2
    out = capsys.readouterr().out.splitlines()
    assert out[-2] == "Problems: 1"
    assert out[-1].startswith("  - ")


def test_loopback_url_is_refused_when_flag_off(tmp_path, site, monkeypatch):
    monkeypatch.setattr(check_quotes, "ALLOW_PRIVATE_HOSTS", False)
    site.pages["/p"] = "<p>alpha</p>"
    f = write(tmp_path, '- "alpha" — %s\n' % site.url("/p"))
    r = check_file(f, state_dir=tmp_path / "state")
    assert r.missed[0].reason == "refused: private address"
    assert site.hits == []
    assert r.no_network is False


def test_metadata_address_refused_without_connecting(tmp_path, monkeypatch):
    import http.client

    def no_connect(self):
        raise AssertionError("connection attempted")

    monkeypatch.setattr(http.client.HTTPConnection, "connect", no_connect)
    monkeypatch.setattr(check_quotes, "ALLOW_PRIVATE_HOSTS", False)
    f = write(tmp_path, '- "alpha" — http://169.254.169.254/latest/meta-data/\n')
    r = check_file(f, state_dir=tmp_path / "state")
    assert r.missed[0].reason == "refused: private address"


@pytest.mark.parametrize("addr", ["100.64.0.1", "::ffff:127.0.0.1", "2002:0a00:0001::1",
                                  "224.0.0.1", "64:ff9b::7f00:1", "64:ff9b:1::5db8:d822", "::a00:1", "ff02::1", "::1",
                                  "2001:0:4136:e378:8000:63bf:3fff:fdd2"])
def test_non_global_addresses_are_refused(tmp_path, monkeypatch, addr):
    import http.client

    family = socket.AF_INET6 if ":" in addr else socket.AF_INET
    monkeypatch.setattr(check_quotes.socket, "getaddrinfo",
                        lambda *a, **k: [(family, socket.SOCK_STREAM, 6, "", (addr, 80))])

    def no_connect(self):
        raise AssertionError("connection attempted")

    monkeypatch.setattr(http.client.HTTPConnection, "connect", no_connect)
    monkeypatch.setattr(check_quotes, "ALLOW_PRIVATE_HOSTS", False)
    f = write(tmp_path, '- "alpha" — http://example.test/x\n')
    r = check_file(f, state_dir=tmp_path / "state")
    assert r.missed[0].reason == "refused: private address"


@pytest.mark.parametrize("addr", ["93.184.216.34", "64:ff9b::5db8:d822"])
def test_global_address_is_allowed_through_the_host_check(monkeypatch, addr):
    family = socket.AF_INET6 if ":" in addr else socket.AF_INET
    monkeypatch.setattr(check_quotes.socket, "getaddrinfo",
                        lambda *a, **k: [(family, socket.SOCK_STREAM, 6, "", (addr, 80))])
    monkeypatch.setattr(check_quotes, "ALLOW_PRIVATE_HOSTS", False)
    check_quotes._refuse_private_host("http://example.test/x")  # no exception


def test_redirect_to_ftp_is_refused(tmp_path, site):
    site.redirects["/r"] = "ftp://127.0.0.1/secret"
    f = write(tmp_path, '- "alpha" — %s\n' % site.url("/r"))
    r = check_file(f, state_dir=tmp_path / "state")
    assert r.found == 0
    assert r.missed[0].reason.startswith("refused")
    assert "scheme" in r.missed[0].reason


def test_redirect_to_private_address_is_refused(monkeypatch):
    import urllib.request

    monkeypatch.setattr(check_quotes, "ALLOW_PRIVATE_HOSTS", False)
    handler = check_quotes._SafeRedirect()
    req = urllib.request.Request("http://example.com/")
    with pytest.raises(FetchError) as e:
        handler.redirect_request(req, None, 302, "Found", {}, "http://169.254.169.254/x")
    assert e.value.reason == "refused: private address"


def test_unclosed_script_tags_normalize_in_linear_time():
    page = "<script " * (2 * 1024 * 1024 // 8)
    start = time.time()
    check_quotes.normalize_page(page)
    assert time.time() - start < 2


def test_script_and_style_text_is_ignored_and_tags_are_boundaries():
    page = "<p>one</p><script>var x = 'secret';</script><style>.a{}</style><b>two</b>"
    assert check_quotes.normalize_page(page) == "one two"


def test_fetch_error_path_with_mixed_reasons_is_not_no_network(tmp_path):
    def mixed(url):
        raise FetchError("404" if "a.example" in url else "network unreachable")

    f = write(tmp_path, '- "a b" — https://a.example/x\n- "c d" — https://b.example/y\n')
    r = check_file(f, fetch=mixed, state_dir=tmp_path / "state")
    assert r.no_network is False


def test_result_name_changes_when_marks_change(tmp_path):
    f = write(tmp_path, '- "words" — https://a.example/x\n')
    before = result_path(f, tmp_path / "state")
    write(tmp_path, '- "words": read it\n', name="research.quote-marks.md")
    after = result_path(f, tmp_path / "state")
    assert before != after
    assert before.parent.name == "quote-checks"
    assert after.suffix == ".json"


def test_read_result_none_after_file_edit(tmp_path, site):
    site.pages["/p"] = "<p>alpha</p>"
    f = write(tmp_path, '- "alpha" — %s\n' % site.url("/p"))
    state = tmp_path / "state"
    saved = check_file(f, state_dir=state)
    again = read_result(f, state)
    assert again is not None
    assert again.found == saved.found == 1
    f.write_bytes(f.read_bytes() + b"\nedited\n")
    assert read_result(f, state) is None


def test_crlf_and_bom(tmp_path, site):
    site.pages["/p"] = "<p>alpha beta</p>"
    body = '- "alpha" — %s\n- "nope nope" — %s\n' % (site.url("/p"), site.url("/p"))
    lf = write(tmp_path, body, name="lf.md")
    crlf = tmp_path / "crlf.md"
    crlf.write_bytes(b"\xef\xbb\xbf" + body.replace("\n", "\r\n").encode("utf-8"))
    a = check_file(lf, state_dir=tmp_path / "s1")
    b = check_file(crlf, state_dir=tmp_path / "s2")
    assert (a.found, a.marked, len(a.missed)) == (b.found, b.marked, len(b.missed)) == (1, 0, 1)
    assert [q.words for q in parse_quotes(crlf.read_text(encoding="utf-8-sig"))] == ["alpha", "nope nope"]


def test_load_marks_ignores_missing_file(tmp_path):
    assert load_marks(tmp_path / "none.quote-marks.md") == set()


def test_state_dir_uses_override_env(monkeypatch, tmp_path):
    monkeypatch.setenv("ALIGNED_CHECK_STATE_DIR", str(tmp_path))
    assert state_dir_mod.state_dir() == tmp_path
    monkeypatch.setenv("ALIGNED_CHECK_STATE_DIR", "")
    assert state_dir_mod.state_dir() == Path.home() / ".cache" / "aligned" / "check-gate"
    monkeypatch.delenv("ALIGNED_CHECK_STATE_DIR")
    assert state_dir_mod.state_dir() == Path.home() / ".cache" / "aligned" / "check-gate"


def test_state_dir_ignores_plugin_data_env(monkeypatch, tmp_path):
    monkeypatch.delenv("ALIGNED_CHECK_STATE_DIR", raising=False)
    monkeypatch.setenv("CLAUDE_PLUGIN_DATA", str(tmp_path))
    assert state_dir_mod.state_dir() == Path.home() / ".cache" / "aligned" / "check-gate"


def _cli(tmp_path, f):
    import os

    env = dict(os.environ, ALIGNED_CHECK_STATE_DIR=str(tmp_path / "plugin-data"))
    return subprocess.run(
        # Same entry point as the CLI, with the test-only flag set so 127.0.0.1 is allowed.
        [sys.executable, "-c",
         "import sys; sys.path.insert(0, sys.argv[1]); import check_quotes as c; "
         "c.ALLOW_PRIVATE_HOSTS = True; sys.exit(c.main(['check_quotes.py', sys.argv[2]]))",
         str(SHARED), str(f)],
        capture_output=True, text=True, env=env, timeout=60,
    )


def test_cli_prints_three_counts_and_problems_line(tmp_path, site):
    site.pages["/p"] = "<p>alpha beta</p>"
    f = write(tmp_path, '- "alpha" — %s\n- "zzz yyy" — %s\n' % (site.url("/p"), site.url("/p")))
    out = _cli(tmp_path, f)
    lines = out.stdout.splitlines()
    assert out.returncode == 1
    assert "Found: 1" in lines
    assert "Marked by hand: 0" in lines
    assert "Missed: 1" in lines
    assert any(site.url("/p") in l and "not on page" in l for l in lines)
    i = lines.index("Problems: 1")
    assert lines[i + 1].startswith("  - ")


def test_cli_exit_0_when_clean(tmp_path, site):
    site.pages["/p"] = "<p>alpha beta</p>"
    f = write(tmp_path, '- "alpha" — %s\n' % site.url("/p"))
    out = _cli(tmp_path, f)
    assert out.returncode == 0
    assert out.stdout.splitlines()[-1] == "Problems: none"


SCRIPT = SHARED / "check_quotes.py"


def _real_cli(tmp_path, f, state):
    import os

    env = dict(os.environ, ALIGNED_CHECK_STATE_DIR=str(state))
    return subprocess.run([sys.executable, str(SCRIPT), str(f)],
                          capture_output=True, text=True, env=env, timeout=60)


@pytest.mark.parametrize("url", ["https://example.com:99999/p", "http://[::1/p"])
def test_bad_url_is_a_miss_with_reason_bad_url(tmp_path, url):
    f = write(tmp_path, '- "alpha beta" — %s\n' % url)
    out = _real_cli(tmp_path, f, tmp_path / "state")
    assert "Traceback" not in out.stderr, out.stderr
    assert out.returncode == 1
    lines = out.stdout.splitlines()
    assert "Missed: 1" in lines
    assert any("(bad URL)" in line for line in lines)
    assert "Problems: 1" in lines
    r = check_file(f, state_dir=tmp_path / "state2")
    assert [m.reason for m in r.missed] == ["bad URL"]


def test_result_that_cannot_be_saved_is_a_problem_and_exit_2(tmp_path):
    f = write(tmp_path, '- "a quote with no url"\n')
    state = tmp_path / "not-a-folder"
    state.write_text("x", encoding="utf-8")  # mkdir under a file fails, even for root
    out = _real_cli(tmp_path, f, state)
    assert "Traceback" not in out.stderr, out.stderr
    assert out.returncode == 2
    lines = out.stdout.splitlines()
    assert lines[-2] == "Problems: 1"
    assert lines[-1].startswith("  - the result could not be saved to %s: " % result_path(f, state))

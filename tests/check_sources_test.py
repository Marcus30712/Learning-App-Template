"""출처 주소 점검 도구 시험. 진짜 인터넷 대신 이 시험이 띄운 작은 서버를 쓴다."""
import http.server
import json
import os
import subprocess
import sys
import threading

import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import check_sources as cs  # noqa: E402


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        import urllib.parse
        code = {"/ok": 200, "/gone": 404, "/boom": 500, "/재고": 200}.get(urllib.parse.unquote(self.path), 404)
        self.send_response(code)
        self.end_headers()
        self.wfile.write(b"x")

    def do_HEAD(self):  # HEAD를 막는 사이트 흉내: 도구가 GET으로 다시 물어야 한다
        self.send_response(405 if self.path == "/ok" else 404)
        self.end_headers()

    def log_message(self, *a):
        pass


@pytest.fixture(scope="module")
def base():
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{srv.server_address[1]}"
    srv.shutdown()


def write(tmp_path, name, sources):
    d = tmp_path / name
    d.mkdir()
    (d / "pack.json").write_text(json.dumps({"id": name, "sources": sources}, ensure_ascii=False), encoding="utf-8")
    return str(d)


def test_reports_alive_and_dead_links(tmp_path, base):
    p = write(tmp_path, "a", [
        {"id": "s1", "title": "살아 있음", "kind": "web", "url": base + "/ok"},
        {"id": "s2", "title": "사라짐", "kind": "web", "url": base + "/gone"},
        {"id": "s3", "title": "주소 없음", "kind": "pdf"},
        {"id": "s4", "title": "이상한 주소", "kind": "web", "url": "javascript:alert(1)"},
        {"id": "s5", "title": "잠깐 아픈 곳", "kind": "web", "url": base + "/boom"},
        {"id": "s6", "title": "한글 주소", "kind": "web", "url": base + "/재고"},
    ])
    rows = cs.check_pack_sources(p)
    by = {r["id"]: r for r in rows}
    assert set(by) == {"s1", "s2", "s4", "s5", "s6"}   # 주소가 없는 출처는 보지 않는다
    assert [by[k]["state"] for k in ("s1", "s2", "s4", "s5", "s6")] == ["ok", "dead", "dead", "unknown", "ok"]
    assert by["s5"]["status"] == 500          # 500은 죽었다고 단정하지 않는다
    assert by["s1"]["ok"] is True and by["s1"]["status"] == 200   # HEAD가 막혀도 GET으로 확인
    assert by["s2"]["ok"] is False and by["s2"]["status"] == 404
    assert by["s4"]["ok"] is False and "http" in by["s4"]["note"]  # http(s)가 아니면 열어 보지 않고 알린다


def test_example_hosts_are_skipped(tmp_path):
    p = write(tmp_path, "e", [{"id": "s1", "title": "가상 도움말", "kind": "web", "url": "https://example.com/help/refund"},
                              {"id": "s2", "title": "가상", "kind": "web", "url": "https://docs.example.org/x"}])
    rows = cs.check_pack_sources(p)
    assert all(r["ok"] and r.get("skipped") for r in rows)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_sources.py"), p], capture_output=True, text=True)
    assert r.returncode == 0 and "웹 출처 0개" in r.stdout and "건너뜀" in r.stdout


def test_unreachable_host_is_reported_not_raised(tmp_path):
    p = write(tmp_path, "b", [{"id": "s1", "title": "없는 곳", "kind": "web", "url": "http://127.0.0.1:9/none"}])
    (row,) = cs.check_pack_sources(p, timeout=2)
    assert row["state"] == "unknown" and row["ok"] is False and row["status"] is None and row["note"]
    r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_sources.py"), p], capture_output=True, text=True)
    assert r.returncode == 0 and "확인 못 함 1" in r.stdout   # 열어 보지 못한 것은 실패로 치지 않고 알린다


def test_cli_exit_code_and_plain_summary(tmp_path, base):
    good = write(tmp_path, "g", [{"id": "s1", "title": "살아 있음", "kind": "web", "url": base + "/ok"}])
    bad = write(tmp_path, "h", [{"id": "s1", "title": "사라짐", "kind": "web", "url": base + "/gone"}])
    run = lambda *a: subprocess.run([sys.executable, os.path.join(ROOT, "tools", "check_sources.py"), *a], capture_output=True, text=True)
    r = run(good)
    assert r.returncode == 0 and "열리지 않는 주소 0" in r.stdout
    r = run(good, bad)
    assert r.returncode == 1 and "열리지 않는 주소 1" in r.stdout and "사라짐" in r.stdout
    assert run().returncode == 2

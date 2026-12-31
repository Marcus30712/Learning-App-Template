#!/usr/bin/env python3
"""출처 주소 점검: 과정(pack.json)의 출처 가운데 웹 주소가 지금도 열리는지 본다.

사용법:
  python3 tools/check_sources.py <과정 ID 또는 폴더> [...]
  python3 tools/check_sources.py --all          data/packs 아래 모든 과정

- 주소(url)가 있는 출처만 본다. http(s)가 아닌 주소는 열어 보지 않고 알린다.
- example.com·example.org·example.net은 본보기용으로 비워 둔 주소라 건너뛴다.
- 먼저 가볍게 물어보고(HEAD), 막혀 있으면 한 번 더 받아 본다(GET).
- 없어진 주소(404·410, 또는 http(s)가 아닌 주소)가 하나라도 있으면 종료 코드 1. 사용법이 틀리면 2.
- 그 밖에 열어 보지 못한 주소(접속 차단, 시간 초과, 403·5xx)는 "확인 못 함"으로 알리기만 한다(종료 코드 0).
- 이 도구는 "주소가 열리는가"만 본다. 그 안에 그 내용이 있는지는 내용 검수(사람·새 눈)가 본다.
"""
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PACKS = os.path.join(ROOT, "data", "packs")
EXAMPLE_HOSTS = ("example.com", "example.org", "example.net")
AGENT = "Mozilla/5.0 (compatible; learning-app-template source check)"


DEAD_CODES = (404, 410)   # "그 쪽이 없어졌다"가 분명한 응답만 죽은 주소로 본다


def _ascii_url(url):
    """한글 등이 든 주소를 요청할 수 있는 모양으로 바꾼다(호스트는 idna, 나머지는 % 표기)."""
    p = urllib.parse.urlsplit(url)
    host = (p.hostname or "").encode("idna").decode("ascii")
    netloc = host + (f":{p.port}" if p.port else "")
    safe = "/%:@?&=+,;~!*'()$-._"
    return urllib.parse.urlunsplit((p.scheme, netloc, urllib.parse.quote(p.path, safe=safe),
                                    urllib.parse.quote(p.query, safe=safe), ""))


def _ask(url, method, timeout):
    req = urllib.request.Request(url, method=method, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as res:
        return res.status


def check_url(url, timeout=15):
    """→ {"state": "ok"|"dead"|"unknown"|"skipped", "ok": bool, "status": int|None, "note": str}. 던지지 않는다.

    dead: http(s)가 아니거나 404·410. unknown: 그 밖의 응답(403·429·5xx), 시간 초과, 연결 실패 — 사이트가
    기계의 접속을 막았거나 잠깐 아픈 것일 수 있어 죽었다고 단정하지 않는다.
    """
    if not isinstance(url, str) or not url.lower().startswith(("http://", "https://")):
        return {"state": "dead", "ok": False, "status": None, "note": "http(s) 주소가 아니에요"}
    host = (urllib.parse.urlsplit(url).hostname or "").lower()
    if host in EXAMPLE_HOSTS or host.endswith(tuple("." + h for h in EXAMPLE_HOSTS)):
        return {"state": "skipped", "ok": True, "status": None, "note": "본보기 주소라 건너뜀", "skipped": True}
    try:
        target = _ascii_url(url)
    except Exception:
        return {"state": "dead", "ok": False, "status": None, "note": "주소 모양이 잘못됐어요"}
    last = {"state": "unknown", "ok": False, "status": None, "note": ""}
    for method in ("HEAD", "GET", "GET"):   # 가볍게 한 번, 막히면 받아 보기, 그래도 안 되면 한 번 더
        try:
            status = _ask(target, method, timeout)
            if 200 <= status < 400:
                return {"state": "ok", "ok": True, "status": status, "note": ""}
            last = {"state": "unknown", "ok": False, "status": status, "note": f"응답 {status}"}
        except urllib.error.HTTPError as e:
            if e.code in DEAD_CODES and method == "GET":
                return {"state": "dead", "ok": False, "status": e.code, "note": f"응답 {e.code}"}
            last = {"state": "dead" if e.code in DEAD_CODES else "unknown", "ok": False, "status": e.code, "note": f"응답 {e.code}"}
        except Exception as e:  # 연결 실패, 시간 초과 등
            last = {"state": "unknown", "ok": False, "status": None, "note": f"연결하지 못했어요 ({type(e).__name__})"}
    return last


def check_pack_sources(path, timeout=15):
    """과정 폴더의 웹 출처를 하나씩 본다. → [{"id", "title", "url", "ok", "status", "note"}]"""
    with open(os.path.join(path, "pack.json"), encoding="utf-8") as f:
        pack = json.load(f)
    rows = []
    for s in pack.get("sources") or []:
        if not isinstance(s, dict) or not s.get("url"):
            continue
        rows.append({"id": s.get("id"), "title": s.get("title"), "url": s["url"], **check_url(s["url"], timeout)})
    return rows


def _resolve(arg):
    return arg if os.path.isdir(arg) else os.path.join(PACKS, arg)


def main(argv):
    args = argv[1:]
    if not args:
        print("사용법: python3 tools/check_sources.py <과정 ID 또는 폴더> [...] | --all")
        return 2
    if args == ["--all"]:
        args = sorted(d for d in os.listdir(PACKS) if os.path.isfile(os.path.join(PACKS, d, "pack.json")))
    dead = total = skipped = unknown = 0
    lines = []
    for a in args:
        path = _resolve(a)
        if not os.path.isfile(os.path.join(path, "pack.json")):
            print(f"과정을 찾을 수 없어요: {a}")
            return 2
        for r in check_pack_sources(path):
            if r.get("skipped"):
                skipped += 1
                continue
            total += 1
            name = os.path.basename(path.rstrip("/"))
            if r["state"] == "dead":
                dead += 1
                lines.append(f"  열리지 않음 [{name}] {r['title']} — {r['url']} ({r['note']})")
            elif r["state"] == "unknown":
                unknown += 1
                lines.append(f"  확인 못 함 [{name}] {r['title']} — {r['url']} ({r['note']}) → 사람이 직접 열어 봐 주세요")
    print(f"웹 출처 {total}개 · 열리지 않는 주소 {dead} · 확인 못 함 {unknown}" + (f" · 본보기 주소 {skipped}개는 건너뜀" if skipped else ""))
    for ln in lines:
        print(ln)
    return 1 if dead else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

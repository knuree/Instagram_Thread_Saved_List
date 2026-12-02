import html
import re
from urllib.parse import urlparse

import requests
from flask import Flask, jsonify, request

app = Flask(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
        "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1"
    ),
    "Accept-Language": "ko-KR,ko;q=0.9,en;q=0.8",
}


def _is_valid_http_url(url: str) -> bool:
    try:
        parsed = urlparse(url.strip())
        return parsed.scheme in ("http", "https") and bool(parsed.netloc)
    except Exception:
        return False


def _extract_meta(text: str) -> tuple[str, str]:
    og_title = re.search(
        r'<meta[^>]+property=["\']og:title["\'][^>]+content=["\']([^"\']*)["\']',
        text,
        re.IGNORECASE,
    )
    if not og_title:
        og_title = re.search(
            r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+property=["\']og:title["\']',
            text,
            re.IGNORECASE,
        )
    og_desc = re.search(
        r'<meta[^>]+property=["\']og:description["\'][^>]+content=["\']([^"\']*)["\']',
        text,
        re.IGNORECASE,
    )
    if not og_desc:
        og_desc = re.search(
            r'<meta[^>]+content=["\']([^"\']*)["\'][^>]+property=["\']og:description["\']',
            text,
            re.IGNORECASE,
        )
    title_tag = re.search(r"<title[^>]*>([^<]+)</title>", text, re.IGNORECASE)

    title = ""
    if og_title:
        title = html.unescape(og_title.group(1)).strip()
    elif title_tag:
        title = html.unescape(title_tag.group(1)).strip()

    desc = ""
    if og_desc:
        desc = html.unescape(og_desc.group(1)).strip()

    return title[:120], desc[:240]


@app.get("/api/load")
def load():
    return jsonify(ok=True)


@app.post("/api/fetch-meta")
def fetch_meta():
    body = request.get_json(silent=True) or {}
    url = (body.get("url") or "").strip()
    if not _is_valid_http_url(url):
        return jsonify(ok=False, reason="올바른 http/https 링크가 아니에요."), 400

    try:
        resp = requests.get(url, headers=HEADERS, timeout=4, allow_redirects=True)
        if resp.status_code in (404, 410):
            return jsonify(ok=False, deleted=True, reason="삭제되었거나 없는 페이지예요.")
        if resp.status_code >= 400:
            return jsonify(ok=False, reason="사이트에서 바로 불러오기를 막아뒀어요. 직접 적어 주세요.")
        title, desc = _extract_meta(resp.text[:80000])
        if not title and not desc:
            return jsonify(ok=False, reason="미리보기 제목을 가져오지 못했어요. 직접 적어 주세요.")
        return jsonify(ok=True, title=title, description=desc)
    except Exception:
        return jsonify(ok=False, reason="연결 시간이 초과되었어요. 직접 적어 주세요.")


@app.post("/api/check-links")
def check_links():
    body = request.get_json(silent=True) or {}
    items = body.get("items") or []
    results = {}

    for item in items[:15]:
        item_id = str(item.get("id") or "")
        url = (item.get("url") or "").strip()
        if not item_id or not _is_valid_http_url(url):
            if item_id:
                results[item_id] = "unknown"
            continue

        try:
            resp = requests.get(url, headers=HEADERS, timeout=3, allow_redirects=True)
            final_url = (resp.url or "").lower()
            if resp.status_code in (404, 410):
                results[item_id] = "deleted"
            elif "accounts/login" in final_url or "login" in urlparse(final_url).path:
                results[item_id] = "unknown"
            elif resp.status_code == 200:
                lower = resp.text[:25000].lower()
                if (
                    "sorry, this page isn't available" in lower
                    or "페이지를 사용할 수 없습니다" in lower
                    or "삭제된 게시물" in lower
                ):
                    results[item_id] = "deleted"
                else:
                    results[item_id] = "alive"
            else:
                results[item_id] = "unknown"
        except Exception:
            results[item_id] = "unknown"

    return jsonify(ok=True, results=results)


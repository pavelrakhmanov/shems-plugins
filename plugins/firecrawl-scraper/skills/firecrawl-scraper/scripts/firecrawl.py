#!/usr/bin/env python3
"""
Firecrawl API v2 client — scrape, crawl, map, extract.
Token loaded from config/token.txt or FIRECRAWL_API_KEY env var.
"""

import os
import sys
import json
import time
import argparse
from pathlib import Path
from typing import Optional, List, Dict, Any

import requests


API_BASE = "https://api.firecrawl.dev/v2"
DEFAULT_POLL_INTERVAL = 2.0  # seconds
DEFAULT_POLL_TIMEOUT = 600   # seconds


# ---------- Token loading ----------

def get_token() -> Optional[str]:
    """Find Firecrawl API key. Priority: config/token.txt → env → .env file."""
    skill_dir = Path(__file__).parent.parent

    token_file = skill_dir / "config" / "token.txt"
    if token_file.exists():
        try:
            token = token_file.read_text().strip()
            if token and not token.startswith("YOUR_"):
                return token
        except Exception:
            pass

    token = os.environ.get("FIRECRAWL_API_KEY")
    if token:
        return token

    env_file = skill_dir / ".env"
    if env_file.exists():
        try:
            for line in env_file.read_text().splitlines():
                if line.startswith("FIRECRAWL_API_KEY="):
                    val = line.split("=", 1)[1].strip().strip('"').strip("'")
                    if val:
                        return val
        except Exception:
            pass

    return None


def _headers(token: str) -> Dict[str, str]:
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


def _handle_http_error(resp: requests.Response, op: str) -> Dict[str, Any]:
    """Convert HTTP error into a friendly result dict."""
    code = resp.status_code
    try:
        body = resp.json()
        msg = body.get("error") or body.get("message") or resp.text
    except Exception:
        msg = resp.text

    if code == 401:
        msg = "Неверный или истёкший Firecrawl API key"
    elif code == 402:
        msg = f"Payment required — лимит тарифа исчерпан: {msg}"
    elif code == 429:
        msg = "Rate limit Firecrawl — подожди и повтори"
    elif code == 404:
        msg = f"Не найдено: {msg}"

    return {"success": False, "error": f"[{op} {code}] {msg}"}


# ---------- Public API ----------

def scrape(
    url: str,
    token: Optional[str] = None,
    formats: Optional[List[str]] = None,
    only_main_content: bool = True,
    wait_for: int = 0,
    proxy: str = "auto",
    timeout: int = 60,
) -> Dict[str, Any]:
    """
    Scrape a single URL. Returns:
      { success: True, data: { markdown, html?, links?, metadata } }
      { success: False, error: str }
    """
    token = token or get_token()
    if not token:
        return {"success": False, "error": _no_token_msg()}

    formats = formats or ["markdown"]
    payload = {
        "url": url,
        "formats": formats,
        "onlyMainContent": only_main_content,
        "waitFor": wait_for,
        "proxy": proxy,
    }
    try:
        resp = requests.post(
            f"{API_BASE}/scrape",
            headers=_headers(token),
            json=payload,
            timeout=timeout + 30,
        )
        if not resp.ok:
            return _handle_http_error(resp, "scrape")
        return resp.json()
    except requests.exceptions.Timeout:
        return {"success": False, "error": f"Таймаут при scrape {url}"}
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Сетевая ошибка: {e}"}


def map_site(
    url: str,
    token: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 5000,
) -> Dict[str, Any]:
    """
    Get the URL map of a site. Returns { success, links: [...] } on success.
    """
    token = token or get_token()
    if not token:
        return {"success": False, "error": _no_token_msg()}

    payload: Dict[str, Any] = {"url": url, "limit": limit}
    if search:
        payload["search"] = search

    try:
        resp = requests.post(
            f"{API_BASE}/map",
            headers=_headers(token),
            json=payload,
            timeout=60,
        )
        if not resp.ok:
            return _handle_http_error(resp, "map")
        return resp.json()
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Сетевая ошибка: {e}"}


def crawl(
    url: str,
    token: Optional[str] = None,
    limit: int = 25,
    include_paths: Optional[List[str]] = None,
    exclude_paths: Optional[List[str]] = None,
    formats: Optional[List[str]] = None,
    poll_interval: float = DEFAULT_POLL_INTERVAL,
    poll_timeout: int = DEFAULT_POLL_TIMEOUT,
) -> Dict[str, Any]:
    """
    Crawl a site. Submits job, polls until completion. Returns aggregated result.
    """
    token = token or get_token()
    if not token:
        return {"success": False, "error": _no_token_msg()}

    payload: Dict[str, Any] = {
        "url": url,
        "limit": limit,
        "scrapeOptions": {
            "formats": formats or ["markdown"],
            "onlyMainContent": True,
        },
    }
    if include_paths:
        payload["includePaths"] = include_paths
    if exclude_paths:
        payload["excludePaths"] = exclude_paths

    # Submit
    try:
        resp = requests.post(
            f"{API_BASE}/crawl",
            headers=_headers(token),
            json=payload,
            timeout=60,
        )
        if not resp.ok:
            return _handle_http_error(resp, "crawl")
        job = resp.json()
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Сетевая ошибка при submit crawl: {e}"}

    job_id = job.get("id")
    if not job_id:
        return {"success": False, "error": f"Crawl не вернул id: {job}"}

    # Poll
    deadline = time.time() + poll_timeout
    aggregated_data: List[Dict[str, Any]] = []
    next_url: Optional[str] = f"{API_BASE}/crawl/{job_id}"

    while time.time() < deadline:
        try:
            status_resp = requests.get(next_url, headers=_headers(token), timeout=60)
        except requests.exceptions.RequestException as e:
            return {"success": False, "error": f"Сетевая ошибка при опросе: {e}"}
        if not status_resp.ok:
            return _handle_http_error(status_resp, "crawl-status")
        body = status_resp.json()
        status = body.get("status")
        data = body.get("data") or []
        aggregated_data.extend(data)

        # Paginate within same status response
        next_page = body.get("next")
        if next_page:
            next_url = next_page
            continue

        if status == "completed":
            return {
                "success": True,
                "status": "completed",
                "total": body.get("total", len(aggregated_data)),
                "completed": body.get("completed", len(aggregated_data)),
                "creditsUsed": body.get("creditsUsed"),
                "data": aggregated_data,
            }
        if status in ("failed", "cancelled"):
            return {"success": False, "error": f"Crawl {status}: {body}"}

        time.sleep(poll_interval)
        next_url = f"{API_BASE}/crawl/{job_id}"

    return {"success": False, "error": f"Crawl таймаут после {poll_timeout}s"}


def extract(
    urls: List[str],
    token: Optional[str] = None,
    prompt: Optional[str] = None,
    schema: Optional[Dict[str, Any]] = None,
    poll_interval: float = DEFAULT_POLL_INTERVAL,
    poll_timeout: int = DEFAULT_POLL_TIMEOUT,
) -> Dict[str, Any]:
    """
    Structured extraction from one or many URLs.
    Either prompt or schema is required (both recommended).
    """
    if not prompt and not schema:
        return {"success": False, "error": "Нужен prompt или schema (лучше оба)"}

    token = token or get_token()
    if not token:
        return {"success": False, "error": _no_token_msg()}

    payload: Dict[str, Any] = {"urls": urls}
    if prompt:
        payload["prompt"] = prompt
    if schema:
        payload["schema"] = schema

    try:
        resp = requests.post(
            f"{API_BASE}/extract",
            headers=_headers(token),
            json=payload,
            timeout=60,
        )
        if not resp.ok:
            return _handle_http_error(resp, "extract")
        job = resp.json()
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"Сетевая ошибка при submit extract: {e}"}

    job_id = job.get("id")
    if not job_id:
        # Some responses may return synchronous result
        if "data" in job:
            return {"success": True, "data": job["data"]}
        return {"success": False, "error": f"Extract не вернул id: {job}"}

    deadline = time.time() + poll_timeout
    while time.time() < deadline:
        try:
            status_resp = requests.get(
                f"{API_BASE}/extract/{job_id}",
                headers=_headers(token),
                timeout=60,
            )
        except requests.exceptions.RequestException as e:
            return {"success": False, "error": f"Сетевая ошибка при опросе extract: {e}"}
        if not status_resp.ok:
            return _handle_http_error(status_resp, "extract-status")
        body = status_resp.json()
        status = body.get("status")
        if status == "completed":
            return {"success": True, "data": body.get("data")}
        if status in ("failed", "cancelled"):
            return {"success": False, "error": f"Extract {status}: {body}"}
        time.sleep(poll_interval)

    return {"success": False, "error": f"Extract таймаут после {poll_timeout}s"}


def _no_token_msg() -> str:
    skill_dir = Path(__file__).parent.parent
    return (
        f"Не найден Firecrawl API key. Положи его в {skill_dir}/config/token.txt "
        f"или установи переменную окружения FIRECRAWL_API_KEY. "
        f"Получить ключ: https://www.firecrawl.dev"
    )


# ---------- CLI ----------

def _print_result(result: Dict[str, Any], output_mode: str = "auto"):
    """Print result to stdout, error to stderr."""
    if not result.get("success", True) and "error" in result:
        print(result["error"], file=sys.stderr)
        sys.exit(1)

    if output_mode == "json":
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return

    # Auto: extract main content if obvious
    data = result.get("data")
    if isinstance(data, dict) and "markdown" in data:
        print(data["markdown"])
    elif isinstance(data, dict) and "html" in data and "markdown" not in data:
        print(data["html"])
    elif isinstance(data, list):
        # crawl result
        for i, page in enumerate(data, 1):
            url = page.get("metadata", {}).get("url", "?")
            print(f"\n===== [{i}/{len(data)}] {url} =====\n")
            print(page.get("markdown", "(no markdown)"))
    elif "links" in result:
        for link in result["links"]:
            print(link)
    else:
        print(json.dumps(result, ensure_ascii=False, indent=2))


def main():
    parser = argparse.ArgumentParser(
        description="Firecrawl API v2 — scrape, crawl, map, extract"
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    # scrape
    p_scrape = sub.add_parser("scrape", help="Скрапинг одной страницы")
    p_scrape.add_argument("url")
    p_scrape.add_argument(
        "--format",
        action="append",
        choices=["markdown", "html", "rawHtml", "links", "screenshot", "summary"],
        help="Формат(ы) вывода (можно несколько)",
    )
    p_scrape.add_argument("--full", action="store_true",
                          help="Не урезать до main content")
    p_scrape.add_argument("--wait", type=int, default=0,
                          help="Wait миллисекунд перед чтением (JS-страницы)")
    p_scrape.add_argument("--proxy", choices=["basic", "enhanced", "auto"],
                          default="auto")
    p_scrape.add_argument("--json", action="store_true",
                          help="Сырой JSON-ответ вместо markdown")

    # map
    p_map = sub.add_parser("map", help="Карта URL сайта")
    p_map.add_argument("url")
    p_map.add_argument("--search", help="Фильтр по подстроке в URL/анкоре")
    p_map.add_argument("--limit", type=int, default=5000)
    p_map.add_argument("--json", action="store_true")

    # crawl
    p_crawl = sub.add_parser("crawl", help="Обход сайта")
    p_crawl.add_argument("url")
    p_crawl.add_argument("--limit", type=int, default=25,
                         help="Максимум страниц (по умолчанию 25)")
    p_crawl.add_argument("--include", action="append",
                         help="Шаблон путей include (regex), можно несколько")
    p_crawl.add_argument("--exclude", action="append",
                         help="Шаблон путей exclude (regex), можно несколько")
    p_crawl.add_argument("--json", action="store_true")
    p_crawl.add_argument("--timeout", type=int, default=DEFAULT_POLL_TIMEOUT)

    # extract
    p_extract = sub.add_parser("extract", help="Structured extraction")
    p_extract.add_argument("urls", nargs="+", help="Один или несколько URL")
    p_extract.add_argument("--prompt", help="LLM-промпт описания нужных данных")
    p_extract.add_argument("--schema", help="JSON Schema (строкой) для результата")
    p_extract.add_argument("--schema-file", help="JSON Schema из файла")
    p_extract.add_argument("--json", action="store_true",
                           help="Сырой JSON (по умолчанию и так JSON)")
    p_extract.add_argument("--timeout", type=int, default=DEFAULT_POLL_TIMEOUT)

    args = parser.parse_args()

    if args.cmd == "scrape":
        result = scrape(
            args.url,
            formats=args.format or ["markdown"],
            only_main_content=not args.full,
            wait_for=args.wait,
            proxy=args.proxy,
        )
        _print_result(result, "json" if args.json else "auto")

    elif args.cmd == "map":
        result = map_site(args.url, search=args.search, limit=args.limit)
        _print_result(result, "json" if args.json else "auto")

    elif args.cmd == "crawl":
        result = crawl(
            args.url,
            limit=args.limit,
            include_paths=args.include,
            exclude_paths=args.exclude,
            poll_timeout=args.timeout,
        )
        _print_result(result, "json" if args.json else "auto")

    elif args.cmd == "extract":
        schema = None
        if args.schema_file:
            schema = json.loads(Path(args.schema_file).read_text())
        elif args.schema:
            schema = json.loads(args.schema)

        result = extract(
            args.urls,
            prompt=args.prompt,
            schema=schema,
            poll_timeout=args.timeout,
        )
        # Extract always JSON output
        if not result.get("success", True):
            print(result.get("error"), file=sys.stderr)
            sys.exit(1)
        print(json.dumps(result.get("data"), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

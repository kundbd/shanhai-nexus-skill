#!/usr/bin/env python3
"""Shanhai Nexus (山海知序) Quotes API CLI client for Agent Skills.

Zero-dependency Python 3.10+ client for https://shanhainexus.com/api/v1/quotes.
Supports AI subscription comparison, full-bucket market analysis, and API relay
monthly cost estimation, plus an offline --demo mode using synthetic sample data.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any

API_URL = "https://shanhainexus.com/api/v1/quotes"
SITE_URL = "https://shanhainexus.com"
ACCOUNT_KEY_URL = "https://shanhainexus.com/account#quote-api"
DOCS_URL = "https://shanhainexus.com/docs/quotes-api"
COMMUNITY_URL = "https://shanhainexus.com/community"
RELAY_CATEGORY_URL = "https://shanhainexus.com/categories/ai-relay"
SERVICES_URL = "https://shanhainexus.com/services?group=all"

ENV_KEY_NAME = "SHANHAI_QUOTE_KEY"
KEY_PATTERN = re.compile(r"^snq_[A-Za-z0-9_-]{43}$")
USER_AGENT = "shanhai-nexus-skill/1.0.1 (+https://github.com/kundbd/shanhai-nexus-skill)"

VALID_CATEGORIES = ("ai", "ai-relay", "vps", "payments", "airport", "vpn")
CATEGORY_LABELS = {
    "ai": "AI 订阅",
    "ai-relay": "AI API 中转",
    "vps": "VPS",
    "payments": "U 卡与支付",
    "airport": "机场",
    "vpn": "VPN",
}

VALID_DELIVERIES = ("topup", "account", "code", "seat", "official", "other")
DELIVERY_LABELS = {
    "topup": "代充",
    "account": "成品号",
    "code": "卡密",
    "seat": "共享席位",
    "official": "官方订阅",
    "other": "其他报价",
}
DELIVERY_ALIASES = {
    "topup": "topup",
    "top-up": "topup",
    "top_up": "topup",
    "recharge": "topup",
    "代充": "topup",
    "直充": "topup",
    "自充": "topup",
    "account": "account",
    "premade": "account",
    "成品号": "account",
    "成品账号": "account",
    "独享号": "account",
    "code": "code",
    "voucher": "code",
    "giftcard": "code",
    "卡密": "code",
    "兑换码": "code",
    "礼品卡": "code",
    "seat": "seat",
    "shared": "seat",
    "共享": "seat",
    "共享席位": "seat",
    "合租": "seat",
    "拼车": "seat",
    "团队席位": "seat",
    "official": "official",
    "官方": "official",
    "官方订阅": "official",
    "官网": "official",
    "other": "other",
    "其他": "other",
    "其他报价": "other",
}

PERIOD_ALIASES = {
    "month": "month",
    "monthly": "month",
    "mo": "month",
    "p1m": "month",
    "月": "month",
    "月付": "month",
    "每月": "month",
    "1个月": "month",
    "1 个月": "month",
    "year": "year",
    "yearly": "year",
    "annual": "year",
    "annually": "year",
    "p1y": "year",
    "年": "year",
    "年付": "year",
    "每年": "year",
    "1年": "year",
    "1 年": "year",
    "input": "每百万输入 Token",
    "输入": "每百万输入 Token",
    "每百万输入": "每百万输入 Token",
    "output": "每百万输出 Token",
    "输出": "每百万输出 Token",
    "每百万输出": "每百万输出 Token",
}

RELAY_INPUT_UNIT = "每百万输入 Token"
RELAY_OUTPUT_UNIT = "每百万输出 Token"
VALID_SORTS = ("price_asc", "price_desc")

DEFAULT_TIMEOUT = 15.0
DEFAULT_LIMIT = 20
MAX_API_LIMIT = 100
DEFAULT_MAX_PAGES = 25
HARD_MAX_PAGES = 60
DEFAULT_MAX_RETRIES = 2
DEFAULT_MAX_RETRY_WAIT = 65.0

INCOMPLETE_REASON_LABELS = {
    "max_pages_exceeded": "匹配总页数超过当前 --max-pages 上限",
    "request_interrupted": "分页拉取过程中发生限频或网络中断",
    "total_changed_during_pagination": "分页拉取期间接口返回的 total 发生变化（报价快照已刷新）",
    "duplicate_quote_ids_across_pages": "跨页检测到重复报价 ID（分页期间数据顺序发生漂移）",
    "unexpected_empty_page": "在未达到 total 之前遇到意外空页",
    "fetched_count_mismatch": "实际去重获取的报价条数与接口 total 不一致",
}

SHOP_PATH_PREFIX_RE = re.compile(r"^/(?:shop|store|merchant|services|s|sites)/[^/]+", re.IGNORECASE)

DEMO_ASSET_PATH = Path(__file__).resolve().parent.parent / "assets" / "sample-quotes.json"


class ShanhaiClientError(Exception):
    """Structured error raised by the Shanhai Nexus API client."""

    def __init__(
        self,
        code: str,
        message: str,
        *,
        status: int | None = None,
        retry_after: int | None = None,
        hint: str | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.retry_after = retry_after
        self.hint = hint

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "ok": False,
            "error": {
                "code": self.code,
                "message": self.message,
            },
        }
        if self.status is not None:
            payload["error"]["http_status"] = self.status
        if self.retry_after is not None:
            payload["error"]["retry_after_seconds"] = self.retry_after
        if self.hint:
            payload["error"]["hint"] = self.hint
        return payload


@dataclass(frozen=True)
class RateLimitInfo:
    limit: int | None = None
    remaining: int | None = None
    retry_after: int | None = None

    def to_dict(self) -> dict[str, int | None]:
        return {
            "limit": self.limit,
            "remaining": self.remaining,
            "retry_after": self.retry_after,
        }


def configure_stdio() -> None:
    """Ensure UTF-8 output on Windows consoles without crashing on CJK text."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def normalize_nfkc(value: str) -> str:
    return unicodedata.normalize("NFKC", value).strip()


def normalize_category(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = normalize_nfkc(value).lower()
    if not cleaned:
        return None
    if cleaned not in VALID_CATEGORIES:
        raise ShanhaiClientError(
            "invalid_parameter",
            f"Unsupported category: {value!r}. Expected one of: {', '.join(VALID_CATEGORIES)}.",
        )
    return cleaned


def normalize_delivery(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = normalize_nfkc(value).lower()
    if not cleaned:
        return None
    mapped = DELIVERY_ALIASES.get(cleaned)
    if not mapped:
        raise ShanhaiClientError(
            "invalid_parameter",
            f"Unsupported delivery: {value!r}. Expected one of: {', '.join(VALID_DELIVERIES)} "
            "(代充/成品号/卡密/共享席位/官方订阅/其他报价).",
        )
    return mapped


def normalize_period(value: str | None) -> str | None:
    if value is None:
        return None
    cleaned = normalize_nfkc(value)
    if not cleaned:
        return None
    return PERIOD_ALIASES.get(cleaned.lower(), cleaned)


def canonical_period_display(value: str | None) -> str:
    if not value:
        return "-"
    cleaned = normalize_nfkc(value)
    lower = cleaned.lower()
    if lower in ("month", "monthly", "mo", "p1m", "月", "月付", "每月", "1个月", "1 个月"):
        return "月"
    if lower in ("year", "yearly", "annual", "annually", "p1y", "年", "年付", "每年", "1年", "1 年"):
        return "年"
    return cleaned


def normalize_sort(value: str | None) -> str:
    if not value:
        return "price_asc"
    cleaned = normalize_nfkc(value).lower()
    if cleaned not in VALID_SORTS:
        raise ShanhaiClientError(
            "invalid_parameter",
            f"Unsupported sort: {value!r}. Expected price_asc or price_desc.",
        )
    return cleaned


def normalize_model_key(value: str) -> str:
    text = normalize_nfkc(value).lower()
    return re.sub(r"[\s_\-\u2010-\u2015]+", "-", text).strip("-")


def normalize_scheme_plan(plan: str | None, product: str | None) -> str:
    """Normalize a relay plan label so input/output rows of the same scheme pair cleanly."""
    raw = normalize_nfkc(plan or product or "")
    # Remove explicit unit suffixes if present, while keeping distinct route/tier tags intact.
    cleaned = re.sub(
        r"(?:\s*[·\-/|()（）]\s*)?(?:每百万(?:输入|输出)\s*token|输入\s*token|输出\s*token|input\s*tokens?|output\s*tokens?)\s*$",
        "",
        raw,
        flags=re.IGNORECASE,
    ).strip()
    return re.sub(r"\s+", " ", cleaned).lower()


def sanitize_cell(value: Any, max_len: int = 80) -> str:
    """Sanitize untrusted text for safe Markdown table rendering."""
    if value is None:
        return "-"
    text = str(value)
    # Remove control characters and flatten newlines.
    text = re.sub(r"[\x00-\x1f\x7f]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return "-"
    if len(text) > max_len:
        text = text[: max_len - 1] + "…"
    # Escape characters that break Markdown tables or formatting.
    text = text.replace("|", "\\|").replace("`", "'").replace("[", "\\[").replace("]", "\\]")
    return text


def safe_http_url(url: Any) -> str | None:
    """Allow only http/https URLs to prevent javascript:/data: link injection."""
    if not isinstance(url, str):
        return None
    cleaned = url.strip()
    if not cleaned:
        return None
    parsed = urllib.parse.urlparse(cleaned)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return None
    return cleaned


def normalize_url_identity(url: str, *, preserve_shop_prefix_only: bool = False) -> str:
    """Normalize an HTTP(S) URL while preserving merchant/shop path segments (never bare-domain truncation)."""
    parsed = urllib.parse.urlparse(url.strip())
    scheme = parsed.scheme.lower()
    netloc = parsed.netloc.lower()
    path = re.sub(r"/{2,}", "/", parsed.path or "")
    if path != "/" and path.endswith("/"):
        path = path.rstrip("/")
    if preserve_shop_prefix_only and path:
        match = SHOP_PATH_PREFIX_RE.match(path)
        if match:
            return f"{scheme}://{netloc}{match.group(0)}"
    query = f"?{parsed.query}" if (parsed.query and not preserve_shop_prefix_only) else ""
    return f"{scheme}://{netloc}{path}{query}"


def merchant_identity_key(quote: dict[str, Any]) -> str:
    """Return a stable unique merchant identifier without collapsing distinct shops on shared platforms."""
    for id_field in ("merchant_id", "site_id", "merchant_slug"):
        raw_id = quote.get(id_field)
        if raw_id is not None and str(raw_id).strip():
            return f"id:{normalize_nfkc(str(raw_id)).lower()}"

    m_url = safe_http_url(quote.get("merchant_url"))
    if m_url:
        return f"merchant_url:{normalize_url_identity(m_url)}"

    norm_name = normalize_nfkc(str(quote.get("merchant") or "")).lower()
    s_url = safe_http_url(quote.get("source_url"))
    if s_url:
        # Preserve shop path (e.g. /shop/123) or full path; never deduplicate by bare domain alone.
        shop_url = normalize_url_identity(s_url, preserve_shop_prefix_only=True)
        return f"source:{norm_name}|{shop_url}"

    if norm_name:
        return f"name:{norm_name}"
    return f"quote:{quote.get('id')}"


def is_valid_price(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and value >= 0


def validate_max_pages(max_pages: int) -> int:
    if not isinstance(max_pages, int) or max_pages < 1 or max_pages > HARD_MAX_PAGES:
        raise ShanhaiClientError(
            "invalid_parameter",
            f"--max-pages must be an integer between 1 and {HARD_MAX_PAGES}.",
        )
    return max_pages


def format_cny(amount: float | None, *, high_precision: bool = False) -> str:
    if amount is None or not math.isfinite(amount):
        return "-"
    prefix = "-¥" if amount < 0 else "¥"
    val = abs(amount)
    if high_precision:
        if val == 0:
            return "¥0.00"
        if val < 0.01:
            return f"{prefix}{val:.6f}".rstrip("0").rstrip(".")
        if val < 1:
            return f"{prefix}{val:.4f}".rstrip("0").rstrip(".")
        formatted = f"{val:.4f}".rstrip("0").rstrip(".")
        if "." in formatted and len(formatted.split(".")[1]) < 2:
            return f"{prefix}{val:.2f}"
        if "." not in formatted:
            return f"{prefix}{val:.2f}"
        return f"{prefix}{formatted}"
    return f"{prefix}{val:,.2f}"


def parse_int_header(headers: Any, name: str) -> int | None:
    if headers is None:
        return None
    raw = headers.get(name)
    if raw is None:
        return None
    try:
        return int(str(raw).strip())
    except ValueError:
        return None


def build_query_params(
    *,
    category: str | None = None,
    product: str | None = None,
    tier: str | None = None,
    period: str | None = None,
    delivery: str | None = None,
    sort: str = "price_asc",
    page: int = 1,
    limit: int = DEFAULT_LIMIT,
) -> dict[str, str]:
    """Validate and construct query parameters matching GET /api/v1/quotes contract."""
    params: dict[str, str] = {}
    cat = normalize_category(category)
    if cat:
        params["category"] = cat
    if product is not None:
        prod = normalize_nfkc(product)
        if prod:
            if len(prod) > 100:
                raise ShanhaiClientError("invalid_parameter", "product must be at most 100 characters.")
            params["product"] = prod
    if tier is not None:
        t = normalize_nfkc(tier)
        if t:
            if len(t) > 100:
                raise ShanhaiClientError("invalid_parameter", "tier must be at most 100 characters.")
            params["tier"] = t
    per = normalize_period(period)
    if per:
        if len(per) > 100:
            raise ShanhaiClientError("invalid_parameter", "period must be at most 100 characters.")
        params["period"] = per
    deliv = normalize_delivery(delivery)
    if deliv:
        params["delivery"] = deliv

    sort_val = normalize_sort(sort)
    params["sort"] = sort_val

    if not isinstance(page, int) or page < 1 or page > 1_000_000:
        raise ShanhaiClientError("invalid_parameter", "page must be an integer between 1 and 1000000.")
    if not isinstance(limit, int) or limit < 1 or limit > MAX_API_LIMIT:
        raise ShanhaiClientError("invalid_parameter", f"limit must be an integer between 1 and {MAX_API_LIMIT}.")
    params["page"] = str(page)
    params["limit"] = str(limit)
    return params


def filter_demo_quotes(rows: list[dict[str, Any]], params: dict[str, str]) -> dict[str, Any]:
    """Apply the exact same filtering, sorting, and pagination rules to offline demo rows."""
    cat = params.get("category")
    prod = params.get("product", "").lower() or None
    tier = params.get("tier", "").lower() or None
    period_target = canonical_period_display(params.get("period")) if params.get("period") else None
    delivery = params.get("delivery")
    sort = params.get("sort", "price_asc")
    page = int(params.get("page", "1"))
    limit = int(params.get("limit", str(DEFAULT_LIMIT)))

    matched: list[dict[str, Any]] = []
    for row in rows:
        if cat and row.get("category") != cat:
            continue
        if prod and str(row.get("product") or "").lower() != prod:
            continue
        if tier and str(row.get("tier") or "").lower() != tier:
            continue
        if period_target and canonical_period_display(row.get("period")) != period_target:
            continue
        if delivery and row.get("delivery") != delivery:
            continue
        matched.append(row)

    matched.sort(key=lambda r: (float(r.get("price_cny", 0.0)), int(r.get("id", 0))))
    if sort == "price_desc":
        matched.reverse()

    offset = (page - 1) * limit
    return {
        "total": len(matched),
        "page": page,
        "limit": limit,
        "data": matched[offset : offset + limit],
    }


def load_demo_dataset(path: Path = DEMO_ASSET_PATH) -> list[dict[str, Any]]:
    if not path.exists():
        raise ShanhaiClientError(
            "demo_asset_missing",
            f"Offline demo dataset not found at {path}.",
        )
    with path.open("r", encoding="utf-8") as fh:
        payload = json.load(fh)
    if not isinstance(payload, dict) or not isinstance(payload.get("quotes"), list):
        raise ShanhaiClientError("demo_asset_invalid", "Offline demo dataset has an unexpected structure.")
    return payload["quotes"]


class ShanhaiQuotesClient:
    """HTTP client for GET https://shanhainexus.com/api/v1/quotes with demo support."""

    def __init__(
        self,
        *,
        api_key: str | None = None,
        demo: bool = False,
        timeout: float = DEFAULT_TIMEOUT,
        max_retries: int = DEFAULT_MAX_RETRIES,
        max_retry_wait: float = DEFAULT_MAX_RETRY_WAIT,
        api_url: str = API_URL,
        opener: Any = None,
        sleep_fn: Any = time.sleep,
        clock_fn: Any = time.time,
        demo_path: Path = DEMO_ASSET_PATH,
    ) -> None:
        self.demo = demo
        self.timeout = max(1.0, float(timeout))
        self.max_retries = max(0, int(max_retries))
        self.max_retry_wait = max(0.0, float(max_retry_wait))
        self.api_url = api_url
        self._opener = opener
        self._sleep = sleep_fn
        self._clock = clock_fn
        self._demo_path = demo_path
        self._demo_rows: list[dict[str, Any]] | None = None
        self.last_rate_limit = RateLimitInfo()
        self.requests_made = 0

        if not self.demo:
            key = api_key if api_key is not None else os.environ.get(ENV_KEY_NAME, "")
            self._api_key = key.strip()
            if not self._api_key:
                raise ShanhaiClientError(
                    "missing_api_key",
                    f"Environment variable {ENV_KEY_NAME} is not set.",
                    hint=(
                        f"前往山海知序个人中心免费申请 Key: {ACCOUNT_KEY_URL} ，然后在本地设置环境变量 "
                        f"{ENV_KEY_NAME}（请勿将 Key 发送给 AI）。如需离线体验，可追加 --demo 参数。"
                    ),
                )
        else:
            self._api_key = ""

    def fetch_page(self, params: dict[str, str]) -> dict[str, Any]:
        if self.demo:
            if self._demo_rows is None:
                self._demo_rows = load_demo_dataset(self._demo_path)
            self.requests_made += 1
            return filter_demo_quotes(self._demo_rows, params)

        query_string = urllib.parse.urlencode(params)
        url = f"{self.api_url}?{query_string}"
        headers = {
            "Authorization": f"Bearer {self._api_key}",
            "Accept": "application/json",
            "User-Agent": USER_AGENT,
        }
        request = urllib.request.Request(url, headers=headers, method="GET")

        attempt = 0
        while True:
            self.requests_made += 1
            try:
                open_fn = self._opener if self._opener is not None else urllib.request.urlopen
                with open_fn(request, timeout=self.timeout) as response:
                    resp_headers = getattr(response, "headers", None)
                    self.last_rate_limit = RateLimitInfo(
                        limit=parse_int_header(resp_headers, "X-RateLimit-Limit"),
                        remaining=parse_int_header(resp_headers, "X-RateLimit-Remaining"),
                    )
                    raw = response.read().decode("utf-8", errors="replace")
                    return self._parse_response_json(raw)
            except urllib.error.HTTPError as exc:
                resp_headers = getattr(exc, "headers", None)
                retry_after = parse_int_header(resp_headers, "Retry-After")
                self.last_rate_limit = RateLimitInfo(
                    limit=parse_int_header(resp_headers, "X-RateLimit-Limit"),
                    remaining=parse_int_header(resp_headers, "X-RateLimit-Remaining"),
                    retry_after=retry_after,
                )
                body_error = self._extract_error_code(exc)
                if exc.code == 401:
                    raise ShanhaiClientError(
                        "invalid_key",
                        "Authentication failed (HTTP 401): SHANHAI_QUOTE_KEY is invalid or revoked.",
                        status=401,
                        hint=f"请检查本地环境变量 {ENV_KEY_NAME}，或在 {ACCOUNT_KEY_URL} 重新申请 Key。",
                    ) from exc
                if exc.code == 400:
                    raise ShanhaiClientError(
                        "invalid_parameter",
                        f"API rejected query parameters (HTTP 400: {body_error or 'invalid_parameter'}).",
                        status=400,
                        hint=f"请检查 category/product/tier/period/delivery/sort/page/limit 参数。文档：{DOCS_URL}",
                    ) from exc
                if exc.code == 429:
                    wait_seconds = retry_after if retry_after is not None else 5
                    if attempt < self.max_retries and wait_seconds <= self.max_retry_wait:
                        attempt += 1
                        self._sleep(wait_seconds)
                        continue
                    raise ShanhaiClientError(
                        "rate_limited",
                        f"Rate limit exceeded (HTTP 429, 30 requests/minute). Retry after {wait_seconds}s.",
                        status=429,
                        retry_after=wait_seconds,
                        hint=f"山海知序报价 API 限频为每分钟 30 次，请等待 {wait_seconds} 秒后重试，或缩小筛选条件减少分页。",
                    ) from exc
                if exc.code >= 500:
                    if attempt < self.max_retries:
                        attempt += 1
                        self._sleep(min(2.0 * attempt, self.max_retry_wait))
                        continue
                    raise ShanhaiClientError(
                        "server_error",
                        f"Shanhai Nexus API returned HTTP {exc.code}.",
                        status=exc.code,
                        hint="服务端暂时异常，请稍后重试。",
                    ) from exc
                raise ShanhaiClientError(
                    "http_error",
                    f"Unexpected HTTP {exc.code} from Shanhai Nexus API ({body_error or 'unknown'}).",
                    status=exc.code,
                ) from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                if attempt < self.max_retries:
                    attempt += 1
                    self._sleep(min(1.5 * attempt, self.max_retry_wait))
                    continue
                raise ShanhaiClientError(
                    "network_error",
                    f"Network error or timeout while contacting Shanhai Nexus API: {exc}",
                    hint="请检查网络连接或稍后重试；也可使用 --demo 体验离线示例。",
                ) from exc

    def _pace_before_next_page(self) -> None:
        """Proactively respect the 30 req/min rate window using X-RateLimit-Remaining."""
        if self.demo:
            return
        remaining = self.last_rate_limit.remaining
        if remaining is not None and remaining <= 0:
            # Wait until the next 1-minute fixed window boundary (plus 0.5s buffer).
            wait_seconds = max(1.0, 60.0 - (float(self._clock()) % 60.0) + 0.5)
            if wait_seconds <= self.max_retry_wait:
                self._sleep(wait_seconds)
            else:
                raise ShanhaiClientError(
                    "rate_limited",
                    f"Per-minute quota exhausted (X-RateLimit-Remaining=0). Next window in ~{math.ceil(wait_seconds)}s.",
                    status=429,
                    retry_after=math.ceil(wait_seconds),
                    hint=f"已用完本分钟 30 次配额，请等待约 {math.ceil(wait_seconds)} 秒后重试。",
                )

    def fetch_all_pages(
        self,
        base_params: dict[str, str],
        *,
        max_pages: int = DEFAULT_MAX_PAGES,
    ) -> dict[str, Any]:
        """Fetch paginated results dynamically up to max_pages using limit=100, verifying snapshot integrity."""
        capped_pages = validate_max_pages(int(max_pages))
        start_time = time.monotonic()
        start_requests = self.requests_made

        params = dict(base_params)
        params["limit"] = str(MAX_API_LIMIT)
        params["page"] = "1"

        first = self.fetch_page(params)
        initial_total = int(first.get("total", 0))
        latest_total = initial_total
        reported_limit = first.get("limit")
        page_size = int(reported_limit) if isinstance(reported_limit, int) and reported_limit >= 1 else MAX_API_LIMIT

        unique_items: list[dict[str, Any]] = []
        seen_ids: set[Any] = set()
        duplicate_ids_skipped = 0
        total_changed = False
        unexpected_empty_page = False
        interrupted_error: dict[str, Any] | None = None

        def ingest(batch: list[dict[str, Any]]) -> None:
            nonlocal duplicate_ids_skipped
            for row in batch:
                qid = row.get("id")
                if qid is not None:
                    if qid in seen_ids:
                        duplicate_ids_skipped += 1
                        continue
                    seen_ids.add(qid)
                unique_items.append(row)

        first_batch = first.get("data", [])
        if initial_total > 0 and not first_batch:
            unexpected_empty_page = True
        ingest(first_batch)

        pages_fetched = 1
        total_pages = max(1, math.ceil(latest_total / page_size)) if latest_total > 0 else 1

        page = 2
        while page <= min(total_pages, capped_pages) and not unexpected_empty_page:
            if len(unique_items) >= latest_total and not total_changed:
                break
            page_params = dict(params)
            page_params["page"] = str(page)
            try:
                self._pace_before_next_page()
                resp = self.fetch_page(page_params)
            except ShanhaiClientError as exc:
                interrupted_error = exc.to_dict()["error"]
                break

            resp_total = int(resp.get("total", latest_total))
            if resp_total != initial_total:
                total_changed = True
                latest_total = resp_total
                total_pages = max(1, math.ceil(latest_total / page_size)) if latest_total > 0 else 1

            batch = resp.get("data", [])
            if not batch:
                if len(unique_items) < latest_total:
                    unexpected_empty_page = True
                break

            ingest(batch)
            pages_fetched += 1
            page += 1

        incomplete_reasons: list[str] = []
        if interrupted_error is not None:
            incomplete_reasons.append("request_interrupted")
        if total_changed:
            incomplete_reasons.append("total_changed_during_pagination")
        if duplicate_ids_skipped > 0:
            incomplete_reasons.append("duplicate_quote_ids_across_pages")
        if unexpected_empty_page:
            incomplete_reasons.append("unexpected_empty_page")
        if total_pages > capped_pages:
            incomplete_reasons.append("max_pages_exceeded")
        if len(unique_items) != latest_total and not incomplete_reasons:
            incomplete_reasons.append("fetched_count_mismatch")

        complete = len(incomplete_reasons) == 0
        return {
            "total": latest_total,
            "initial_total": initial_total,
            "page_size": page_size,
            "fetched": len(unique_items),
            "pages_fetched": pages_fetched,
            "total_pages": total_pages,
            "max_pages": capped_pages,
            "duplicate_ids_skipped": duplicate_ids_skipped,
            "total_changed": total_changed,
            "unexpected_empty_page": unexpected_empty_page,
            "incomplete_reasons": incomplete_reasons,
            "complete": complete,
            "interrupted_error": interrupted_error,
            "requests_made": self.requests_made - start_requests,
            "elapsed_seconds": round(time.monotonic() - start_time, 3),
            "data": unique_items,
        }

    def fetch_distinct_merchants(
        self,
        base_params: dict[str, str],
        *,
        target_page: int = 1,
        target_limit: int = DEFAULT_LIMIT,
        max_pages: int = DEFAULT_MAX_PAGES,
    ) -> dict[str, Any]:
        """Paginate as needed to return top distinct merchants per comparable bucket."""
        capped_pages = validate_max_pages(int(max_pages))
        start_time = time.monotonic()
        start_requests = self.requests_made
        sort_dir = base_params.get("sort", "price_asc")
        needed_entries = target_page * target_limit

        scan_params = dict(base_params)
        scan_params["limit"] = str(MAX_API_LIMIT)
        scan_params["page"] = "1"

        first = self.fetch_page(scan_params)
        initial_total = int(first.get("total", 0))
        latest_total = initial_total
        reported_limit = first.get("limit")
        page_size = int(reported_limit) if isinstance(reported_limit, int) and reported_limit >= 1 else MAX_API_LIMIT
        total_pages = max(1, math.ceil(latest_total / page_size)) if latest_total > 0 else 1

        seen_quote_ids: set[Any] = set()
        scanned_quotes = 0
        duplicate_ids_skipped = 0
        total_changed = False
        unexpected_empty_page = False
        interrupted_error: dict[str, Any] | None = None

        # Deduplicate strictly per (comparable bucket, unique merchant identity).
        best_by_key: dict[tuple[tuple[str, str, str, str, str], str], dict[str, Any]] = {}
        ordered_keys: list[tuple[tuple[str, str, str, str, str], str]] = []
        distinct_merchant_ids: set[str] = set()

        def is_better(candidate: dict[str, Any], existing: dict[str, Any]) -> bool:
            c_price = float(candidate["price_cny"])
            e_price = float(existing["price_cny"])
            if sort_dir == "price_desc":
                return c_price > e_price
            return c_price < e_price

        def ingest(batch: list[dict[str, Any]]) -> None:
            nonlocal scanned_quotes, duplicate_ids_skipped
            for row in batch:
                qid = row.get("id")
                if qid is not None:
                    if qid in seen_quote_ids:
                        duplicate_ids_skipped += 1
                        continue
                    seen_quote_ids.add(qid)
                scanned_quotes += 1
                if not is_valid_price(row.get("price_cny")):
                    continue
                bucket = quote_bucket_key(row)
                m_key = merchant_identity_key(row)
                distinct_merchant_ids.add(m_key)
                comp_key = (bucket, m_key)
                if comp_key not in best_by_key:
                    best_by_key[comp_key] = row
                    ordered_keys.append(comp_key)
                elif is_better(row, best_by_key[comp_key]):
                    best_by_key[comp_key] = row

        first_batch = first.get("data", [])
        if initial_total > 0 and not first_batch:
            unexpected_empty_page = True
        ingest(first_batch)
        pages_fetched = 1

        page = 2
        while (
            len(ordered_keys) < needed_entries
            and page <= min(total_pages, capped_pages)
            and not unexpected_empty_page
        ):
            page_params = dict(scan_params)
            page_params["page"] = str(page)
            try:
                self._pace_before_next_page()
                resp = self.fetch_page(page_params)
            except ShanhaiClientError as exc:
                interrupted_error = exc.to_dict()["error"]
                break

            resp_total = int(resp.get("total", latest_total))
            if resp_total != initial_total:
                total_changed = True
                latest_total = resp_total
                total_pages = max(1, math.ceil(latest_total / page_size)) if latest_total > 0 else 1

            batch = resp.get("data", [])
            if not batch:
                if scanned_quotes < latest_total:
                    unexpected_empty_page = True
                break

            ingest(batch)
            pages_fetched += 1
            page += 1

        selected = [best_by_key[k] for k in ordered_keys]
        selected.sort(
            key=lambda r: (float(r["price_cny"]), int(r.get("id") or 0)),
            reverse=(sort_dir == "price_desc"),
        )
        offset = (target_page - 1) * target_limit
        returned = selected[offset : offset + target_limit]
        exhausted = (
            interrupted_error is None
            and (pages_fetched >= total_pages or scanned_quotes >= latest_total)
        )

        return {
            "total": latest_total,
            "page": target_page,
            "limit": target_limit,
            "data": returned,
            "distinct_summary": {
                "enabled": True,
                "total_quotes": latest_total,
                "scanned_quotes": scanned_quotes,
                "distinct_merchants_found": len(distinct_merchant_ids),
                "distinct_bucket_merchants_found": len(selected),
                "returned_count": len(returned),
                "requested_limit": target_limit,
                "pages_fetched": pages_fetched,
                "total_pages": total_pages,
                "max_pages": capped_pages,
                "exhausted": exhausted,
                "duplicate_ids_skipped": duplicate_ids_skipped,
                "total_changed": total_changed,
                "unexpected_empty_page": unexpected_empty_page,
                "interrupted_error": interrupted_error,
                "requests_made": self.requests_made - start_requests,
                "elapsed_seconds": round(time.monotonic() - start_time, 3),
            },
        }

    @staticmethod
    def _parse_response_json(raw: str) -> dict[str, Any]:
        try:
            parsed = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ShanhaiClientError(
                "invalid_response",
                "API returned non-JSON response.",
            ) from exc
        if not isinstance(parsed, dict) or not isinstance(parsed.get("data"), list) or "total" not in parsed:
            raise ShanhaiClientError(
                "invalid_response",
                "API response JSON did not match expected {total, page, limit, data} schema.",
            )
        return parsed

    @staticmethod
    def _extract_error_code(exc: urllib.error.HTTPError) -> str | None:
        try:
            raw = exc.read().decode("utf-8", errors="replace")
            data = json.loads(raw)
            if isinstance(data, dict) and isinstance(data.get("error"), str):
                return data["error"]
        except Exception:
            return None
        return None


def percentile_inc(sorted_values: list[float], p: float) -> float:
    """Compute inclusive linear-interpolated percentile (R-7 / Excel PERCENTILE.INC)."""
    if not sorted_values:
        raise ValueError("Cannot compute percentile of empty sequence.")
    n = len(sorted_values)
    if n == 1:
        return sorted_values[0]
    pos = p * (n - 1)
    lo = math.floor(pos)
    hi = math.ceil(pos)
    if lo == hi:
        return sorted_values[lo]
    frac = pos - lo
    return sorted_values[lo] + frac * (sorted_values[hi] - sorted_values[lo])


def quote_bucket_key(quote: dict[str, Any]) -> tuple[str, str, str, str, str]:
    return (
        str(quote.get("category") or ""),
        str(quote.get("product") or ""),
        str(quote.get("tier") or ""),
        canonical_period_display(quote.get("period")),
        str(quote.get("delivery") or ""),
    )


def format_bucket_label(bucket: tuple[str, str, str, str, str]) -> str:
    category, product, tier, period, delivery = bucket
    parts: list[str] = []
    if category:
        parts.append(CATEGORY_LABELS.get(category, category))
    if product:
        parts.append(product)
    if tier:
        parts.append(tier)
    if period and period != "-":
        parts.append(period)
    if delivery:
        parts.append(DELIVERY_LABELS.get(delivery, delivery))
    return " / ".join(parts) if parts else "未分类"


def quote_provenance(quote: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": quote.get("id"),
        "merchant": quote.get("merchant"),
        "plan": quote.get("plan"),
        "price_cny": quote.get("price_cny"),
        "observed_at": quote.get("observed_at"),
        "reference_only": bool(quote.get("reference_only")),
        "merchant_url": safe_http_url(quote.get("merchant_url")),
        "source_url": safe_http_url(quote.get("source_url")),
    }


def compute_bucket_stats(
    quotes: list[dict[str, Any]],
    *,
    compare_price: float | None = None,
) -> dict[str, Any]:
    """Compute market price statistics for a single homogeneous bucket."""
    valid_quotes: list[dict[str, Any]] = []
    for q in quotes:
        if is_valid_price(q.get("price_cny")):
            valid_quotes.append(q)

    valid_quotes.sort(key=lambda q: (float(q["price_cny"]), int(q.get("id") or 0)))
    prices = [float(q["price_cny"]) for q in valid_quotes]
    merchants = {merchant_identity_key(q) for q in valid_quotes}
    reference_only_count = sum(1 for q in valid_quotes if q.get("reference_only") is True)

    if not prices:
        return {
            "valid_quotes": 0,
            "merchant_count": 0,
            "reference_only_count": 0,
            "statistics": None,
            "comparison": None,
        }

    mean_val = sum(prices) / len(prices)
    median_val = percentile_inc(prices, 0.5)
    q1_val = percentile_inc(prices, 0.25) if len(prices) >= 4 else None
    q3_val = percentile_inc(prices, 0.75) if len(prices) >= 4 else None

    stats: dict[str, Any] = {
        "min_cny": round(prices[0], 6),
        "max_cny": round(prices[-1], 6),
        "mean_cny": round(mean_val, 4),
        "median_cny": round(median_val, 4),
        "q1_cny": round(q1_val, 4) if q1_val is not None else None,
        "q3_cny": round(q3_val, 4) if q3_val is not None else None,
        "quartile_method": "linear_interpolation_inclusive" if q1_val is not None else "insufficient_sample_lt_4",
        "low_sample_warning": len(prices) < 5,
        "lowest_quote": quote_provenance(valid_quotes[0]),
        "highest_quote": quote_provenance(valid_quotes[-1]),
    }

    comparison: dict[str, Any] | None = None
    if compare_price is not None:
        diff_median = compare_price - median_val
        diff_median_pct = (diff_median / median_val * 100.0) if median_val > 0 else None
        le_count = sum(1 for p in prices if p <= compare_price)
        percentile_rank = le_count / len(prices) * 100.0

        if compare_price < prices[0]:
            band = "低于当前市场最低价"
        elif compare_price > prices[-1]:
            band = "高于当前市场最高价"
        elif q1_val is not None and q3_val is not None:
            if compare_price < q1_val:
                band = "低位区间（最低价至 Q1 之间）"
            elif compare_price <= q3_val:
                band = "常见四分位区间（Q1–Q3 内）"
            else:
                band = "高位区间（Q3 至最高价之间）"
        else:
            band = "样本不足 4 条，仅与中位数及极值对比"

        comparison = {
            "target_price_cny": compare_price,
            "diff_from_median_cny": round(diff_median, 4),
            "diff_from_median_pct": round(diff_median_pct, 2) if diff_median_pct is not None else None,
            "diff_from_min_cny": round(compare_price - prices[0], 4),
            "diff_from_max_cny": round(compare_price - prices[-1], 4),
            "percentile_rank": round(percentile_rank, 1),
            "position_band": band,
        }

    return {
        "valid_quotes": len(prices),
        "merchant_count": len(merchants),
        "reference_only_count": reference_only_count,
        "statistics": stats,
        "comparison": comparison,
    }


def estimate_relay_costs(
    quotes: list[dict[str, Any]],
    *,
    input_millions: float,
    output_millions: float,
) -> dict[str, Any]:
    """Pair input and output token quotes strictly per (merchant, model, pricing scheme)."""
    groups: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    non_token_quotes = 0

    for q in quotes:
        period = normalize_nfkc(str(q.get("period") or ""))
        if period == RELAY_INPUT_UNIT:
            side = "input"
        elif period == RELAY_OUTPUT_UNIT:
            side = "output"
        else:
            non_token_quotes += 1
            continue

        if not is_valid_price(q.get("price_cny")):
            continue

        merchant_url = safe_http_url(q.get("merchant_url")) or ""
        merchant_name = str(q.get("merchant") or "未知商家")
        merchant_key = merchant_identity_key(q)
        model_display = str(q.get("product") or q.get("plan") or "")
        model_key = normalize_model_key(model_display)
        scheme_plan = normalize_scheme_plan(q.get("plan"), q.get("product"))
        source_url = safe_http_url(q.get("source_url")) or ""

        group_key = (merchant_key, model_key, scheme_plan, source_url)
        entry = groups.setdefault(
            group_key,
            {
                "merchant": merchant_name,
                "merchant_url": merchant_url or None,
                "model": model_display,
                "plan": q.get("plan") or model_display,
                "source_url": source_url or None,
                "input_quotes": [],
                "output_quotes": [],
            },
        )
        entry[f"{side}_quotes"].append(q)

    estimates: list[dict[str, Any]] = []
    incomplete: list[dict[str, Any]] = []

    for entry in groups.values():
        in_list = entry["input_quotes"]
        out_list = entry["output_quotes"]
        in_prices = sorted({float(q["price_cny"]) for q in in_list})
        out_prices = sorted({float(q["price_cny"]) for q in out_list})

        missing_reasons: list[str] = []
        if input_millions > 0 and not in_list:
            missing_reasons.append(f"缺失「{RELAY_INPUT_UNIT}」报价")
        if output_millions > 0 and not out_list:
            missing_reasons.append(f"缺失「{RELAY_OUTPUT_UNIT}」报价")
        if input_millions > 0 and len(in_prices) > 1:
            missing_reasons.append(f"同一方案存在多个冲突的输入单价 ({', '.join(format_cny(p, high_precision=True) for p in in_prices)})")
        if output_millions > 0 and len(out_prices) > 1:
            missing_reasons.append(f"同一方案存在多个冲突的输出单价 ({', '.join(format_cny(p, high_precision=True) for p in out_prices)})")

        if missing_reasons:
            incomplete.append(
                {
                    "merchant": entry["merchant"],
                    "merchant_url": entry["merchant_url"],
                    "model": entry["model"],
                    "plan": entry["plan"],
                    "source_url": entry["source_url"],
                    "input_price_cny_per_1m": in_prices[0] if len(in_prices) == 1 else None,
                    "output_price_cny_per_1m": out_prices[0] if len(out_prices) == 1 else None,
                    "reasons": missing_reasons,
                }
            )
            continue

        in_quote = in_list[0] if in_list else None
        out_quote = out_list[0] if out_list else None
        in_unit_price = float(in_quote["price_cny"]) if in_quote else None
        out_unit_price = float(out_quote["price_cny"]) if out_quote else None

        in_cost = (input_millions * in_unit_price) if (input_millions > 0 and in_unit_price is not None) else 0.0
        out_cost = (output_millions * out_unit_price) if (output_millions > 0 and out_unit_price is not None) else 0.0
        total_cost = in_cost + out_cost

        observed_times = [str(q.get("observed_at")) for q in (in_quote, out_quote) if q and q.get("observed_at")]
        observed_at = max(observed_times) if observed_times else None
        ref_only = any(bool(q.get("reference_only")) for q in (in_quote, out_quote) if q)

        formula_parts: list[str] = []
        if input_millions > 0 and in_unit_price is not None:
            formula_parts.append(f"{input_millions:g}M × {format_cny(in_unit_price, high_precision=True)}")
        if output_millions > 0 and out_unit_price is not None:
            formula_parts.append(f"{output_millions:g}M × {format_cny(out_unit_price, high_precision=True)}")

        estimates.append(
            {
                "merchant": entry["merchant"],
                "merchant_url": entry["merchant_url"],
                "model": entry["model"],
                "plan": entry["plan"],
                "source_url": entry["source_url"],
                "input_unit": RELAY_INPUT_UNIT if in_quote else None,
                "output_unit": RELAY_OUTPUT_UNIT if out_quote else None,
                "input_price_cny_per_1m": in_unit_price,
                "output_price_cny_per_1m": out_unit_price,
                "input_cost_cny": round(in_cost, 6),
                "output_cost_cny": round(out_cost, 6),
                "estimated_monthly_cny": round(total_cost, 6),
                "calculation": " + ".join(formula_parts) if formula_parts else "0",
                "observed_at": observed_at,
                "reference_only": ref_only,
            }
        )

    estimates.sort(key=lambda item: (item["estimated_monthly_cny"], item["merchant"]))
    incomplete.sort(key=lambda item: item["merchant"])

    return {
        "input_millions": input_millions,
        "output_millions": output_millions,
        "matched_schemes": len(estimates),
        "incomplete_schemes": len(incomplete),
        "ignored_non_token_quotes": non_token_quotes,
        "estimates": estimates,
        "incomplete": incomplete,
    }


def render_demo_banner(demo: bool) -> list[str]:
    if not demo:
        return []
    return [
        "> **[离线演示数据 / Offline Demo Data]** 以下结果为内置脱敏模拟样本，仅用于功能演示，并非山海知序实时行情。",
        "",
    ]


def render_source_footer(demo: bool, rate_limit: RateLimitInfo | None = None) -> list[str]:
    lines = [""]
    if demo:
        lines.append(
            f"- 数据来源：内置离线模拟样本（正式数据请配置 `SHANHAI_QUOTE_KEY` 接入 [山海知序]({SITE_URL}) 公开报价 API）"
        )
    else:
        rl_note = ""
        if rate_limit and rate_limit.remaining is not None and rate_limit.limit is not None:
            rl_note = f"（本分钟剩余配额：{rate_limit.remaining}/{rate_limit.limit}）"
        lines.append(
            f"- 数据来源：[山海知序 Shanhai Nexus]({SITE_URL}) 公开报价 API{rl_note}"
        )
    lines.append(
        f"- 核对建议：低价不等于推荐；购买前请点击商家详情页与原商品链接核对最新价格、库存、交付与退款条件，并在 [评论社区]({COMMUNITY_URL}) 查看用户反馈。"
    )
    return lines


def render_compare_markdown(payload: dict[str, Any]) -> str:
    demo = payload["data_source"] == "offline_demo"
    lines = render_demo_banner(demo)
    lines.append("## 山海知序报价查询结果")
    lines.append("")

    filters = payload["filters"]
    filter_summary = ", ".join(f"`{k}={v}`" for k, v in filters.items() if k not in ("page", "limit"))
    distinct = payload.get("distinct_merchants")
    if distinct and distinct.get("enabled"):
        mode_desc = "保留每家商家最高有效报价" if filters.get("sort") == "price_desc" else "保留每家商家最低有效报价"
        lines.append(f"- 筛选条件：{filter_summary or '全部公开报价'} | 去重模式：**按独立商家去重**（{mode_desc}）")
        lines.append(
            f"- 数量统计：匹配报价总数 **{distinct['total_quotes']}** 条 | "
            f"已扫描 **{distinct['scanned_quotes']}** 条（{distinct['pages_fetched']}/{distinct['total_pages']} 页） | "
            f"扫描范围内独立商家数 **{distinct['distinct_merchants_found']}** 家 | "
            f"实际返回 **{distinct['returned_count']}** 家（请求第 {payload['page']} 页，每页 {payload['limit']} 家）"
        )
        lines.append(
            f"- 请求统计：共发送 **{distinct['requests_made']}** 次请求，耗时 **{distinct['elapsed_seconds']:.2f}s**"
        )
        if distinct["returned_count"] < distinct["requested_limit"]:
            if distinct["exhausted"]:
                lines.append(
                    f"> **商家数量说明**：已扫描全部匹配报价，独立商家总数为 **{distinct['distinct_merchants_found']}** 家，"
                    f"少于请求的 {distinct['requested_limit']} 家。"
                )
            else:
                lines.append(
                    f"> **扫描上限提醒**：受 `--max-pages={distinct['max_pages']}` 或中途请求中断限制，"
                    f"当前仅返回 **{distinct['returned_count']}** 家独立商家。"
                )
                if distinct.get("interrupted_error"):
                    lines.append(f"> 中断原因：{distinct['interrupted_error'].get('message')}")
    else:
        lines.append(
            f"- 筛选条件：{filter_summary or '全部公开报价'} | 匹配报价总数：**{payload['total']}** 条 | "
            f"当前展示：第 {payload['page']} 页（本页 {len(payload['data'])} 条报价，每页上限 {payload['limit']} 条）"
        )
    lines.append("")

    if not payload["data"]:
        lines.append("未查询到符合条件的公开报价。结果受筛选条件及当前请求来源地区展示规则影响。")
        lines.append(f"可前往 [山海知序服务目录]({SERVICES_URL}) 进一步查看。")
        lines.extend(render_source_footer(demo, RateLimitInfo(**payload["rate_limit"])))
        return "\n".join(lines)

    buckets: dict[tuple[str, str, str, str, str], list[dict[str, Any]]] = {}
    for row in payload["data"]:
        buckets.setdefault(quote_bucket_key(row), []).append(row)

    if len(buckets) > 1:
        lines.append(
            f"> **分桶提醒**：当前结果包含 **{len(buckets)}** 个不同产品/等级/周期/交付方式组合。"
            "不同交付方式、订阅等级与周期不可直接混比，以下已分组列出。"
        )
        lines.append("")

    for bucket, rows in buckets.items():
        if len(buckets) > 1:
            lines.append(f"### {format_bucket_label(bucket)}（{len(rows)} 条）")
            lines.append("")
        high_prec = any(
            normalize_nfkc(str(r.get("period") or "")) in (RELAY_INPUT_UNIT, RELAY_OUTPUT_UNIT)
            for r in rows
        )
        lines.append("| 商家 | 商品/套餐 | 交付方式 | 周期/单位 | 人民币报价 | 观测时间 | 备注 | 链接 |")
        lines.append("| --- | --- | --- | --- | ---: | --- | --- | --- |")
        for row in rows:
            merchant = sanitize_cell(row.get("merchant"), 36)
            plan = sanitize_cell(row.get("plan"), 48)
            delivery = DELIVERY_LABELS.get(str(row.get("delivery") or ""), "-")
            period = sanitize_cell(canonical_period_display(row.get("period")), 24)
            price = format_cny(row.get("price_cny"), high_precision=high_prec)
            observed = sanitize_cell(row.get("observed_at"), 24)
            note = "第三方参考价" if row.get("reference_only") else "常规观测"
            m_url = safe_http_url(row.get("merchant_url"))
            s_url = safe_http_url(row.get("source_url"))
            link_parts: list[str] = []
            if m_url:
                link_parts.append(f"[商家页]({m_url})")
            if s_url:
                link_parts.append(f"[原商品页]({s_url})")
            links = " · ".join(link_parts) if link_parts else "-"
            lines.append(f"| {merchant} | {plan} | {delivery} | {period} | {price} | {observed} | {note} | {links} |")
        lines.append("")

    lines.extend(render_source_footer(demo, RateLimitInfo(**payload["rate_limit"])))
    return "\n".join(lines)


def render_analyze_markdown(payload: dict[str, Any]) -> str:
    demo = payload["data_source"] == "offline_demo"
    lines = render_demo_banner(demo)
    lines.append("## 山海知序市场行情分析")
    lines.append("")

    filters = payload["filters"]
    filter_summary = ", ".join(f"`{k}={v}`" for k, v in filters.items() if k not in ("page", "limit", "sort"))
    cov = payload["coverage"]
    lines.append(f"- 筛选条件：{filter_summary or '全部公开报价'}")
    lines.append(
        f"- 数据覆盖：API 返回总数 **{cov['total']}** 条 | 实际去重获取 **{cov['fetched']}** 条"
        f"（{cov['pages_fetched']}/{cov['total_pages']} 页，上限 {cov['max_pages']} 页，"
        f"{'完整覆盖' if cov['complete'] else '未完整覆盖'}）"
    )
    if "requests_made" in cov and "elapsed_seconds" in cov:
        lines.append(f"- 请求统计：共发送 **{cov['requests_made']}** 次请求，耗时 **{cov['elapsed_seconds']:.2f}s**")
    lines.append("")

    if cov["total"] == 0:
        lines.append("未找到匹配的公开报价，无法生成市场行情统计。")
        lines.extend(render_source_footer(demo, RateLimitInfo(**payload["rate_limit"])))
        return "\n".join(lines)

    if not cov["complete"]:
        reasons = [INCOMPLETE_REASON_LABELS.get(r, r) for r in cov.get("incomplete_reasons", [])]
        reason_text = "；".join(reasons) if reasons else "未能完整获取全部有效分页"
        lines.append(
            f"> **覆盖不完整警告**：接口返回总计 {cov['total']} 条报价，实际去重获取 {cov['fetched']} 条（{reason_text}）。"
            "为避免生成误导性的全市场分布统计，已跳过本次统计。"
        )
        if cov.get("duplicate_ids_skipped"):
            lines.append(f"> 跨页重复跳过：{cov['duplicate_ids_skipped']} 条。")
        if cov.get("total_changed"):
            lines.append(f"> 分页期间总数变化：首页 total={cov.get('initial_total')} -> 后续 total={cov['total']}。")
        if cov.get("interrupted_error"):
            lines.append(f"> 中断原因：{cov['interrupted_error'].get('message')}")
        lines.append(
            f"> 建议：请补充更精确的 `product`、`tier`、`period`、`delivery` 条件，"
            f"或在合法范围内调高 `--max-pages`（最高 {HARD_MAX_PAGES}）后重试。"
        )
        lines.extend(render_source_footer(demo, RateLimitInfo(**payload["rate_limit"])))
        return "\n".join(lines)

    buckets = payload["buckets"]
    if len(buckets) > 1:
        lines.append(
            f"> **分桶提示**：查询结果跨越 **{len(buckets)}** 个不同的产品/等级/周期/交付方式组合。"
            "为避免误导，以下严格按同口径分桶分别统计，不合并计算。"
        )
        lines.append("")

    for item in buckets:
        stats = item["statistics"]
        lines.append(f"### {item['label']}")
        lines.append("")
        if not stats:
            lines.append("无有效数值报价。")
            lines.append("")
            continue

        high_prec = item["bucket"]["period"] in (RELAY_INPUT_UNIT, RELAY_OUTPUT_UNIT)
        lines.append("| 指标 | 数值 |")
        lines.append("| --- | ---: |")
        lines.append(f"| 有效报价数 | {item['valid_quotes']} |")
        lines.append(f"| 去重商家数 | {item['merchant_count']} |")
        lines.append(f"| 第三方参考价条数 | {item['reference_only_count']} |")
        lines.append(f"| 最低价 | {format_cny(stats['min_cny'], high_precision=high_prec)} |")
        if stats["q1_cny"] is not None and stats["q3_cny"] is not None:
            lines.append(
                f"| 四分位区间 (Q1–Q3) | {format_cny(stats['q1_cny'], high_precision=high_prec)} – "
                f"{format_cny(stats['q3_cny'], high_precision=high_prec)} |"
            )
        else:
            lines.append("| 四分位区间 (Q1–Q3) | 样本不足 4 条，暂不计算 |")
        lines.append(f"| 中位数 | {format_cny(stats['median_cny'], high_precision=high_prec)} |")
        lines.append(f"| 平均价 | {format_cny(stats['mean_cny'], high_precision=high_prec)} |")
        lines.append(f"| 最高价 | {format_cny(stats['max_cny'], high_precision=high_prec)} |")
        lines.append("")

        if stats.get("low_sample_warning"):
            lines.append(f"- 样本提醒：该分桶仅包含 {item['valid_quotes']} 条报价，统计波动可能较大。")

        low_q = stats["lowest_quote"]
        high_q = stats["highest_quote"]
        low_link = f"（[商家页]({low_q['merchant_url']})）" if low_q.get("merchant_url") else ""
        high_link = f"（[商家页]({high_q['merchant_url']})）" if high_q.get("merchant_url") else ""
        lines.append(
            f"- 最低价来源：{sanitize_cell(low_q.get('merchant'), 40)}{low_link} · "
            f"{sanitize_cell(low_q.get('plan'), 48)} · 观测时间 {sanitize_cell(low_q.get('observed_at'), 24)}"
            f"{'（第三方参考价）' if low_q.get('reference_only') else ''}"
        )
        lines.append(
            f"- 最高价来源：{sanitize_cell(high_q.get('merchant'), 40)}{high_link} · "
            f"{sanitize_cell(high_q.get('plan'), 48)} · 观测时间 {sanitize_cell(high_q.get('observed_at'), 24)}"
            f"{'（第三方参考价）' if high_q.get('reference_only') else ''}"
        )

        comp = item.get("comparison")
        if comp:
            sign = "+" if comp["diff_from_median_cny"] >= 0 else ""
            pct_str = f"（{sign}{comp['diff_from_median_pct']:.2f}%）" if comp["diff_from_median_pct"] is not None else ""
            lines.append(
                f"- 指定报价对比（{format_cny(comp['target_price_cny'], high_precision=high_prec)}）："
                f"较中位数 {sign}{format_cny(comp['diff_from_median_cny'], high_precision=high_prec)}{pct_str}，"
                f"处于约 **{comp['percentile_rank']:.1f}%** 分位，{comp['position_band']}。"
            )
        lines.append("")

    lines.extend(render_source_footer(demo, RateLimitInfo(**payload["rate_limit"])))
    return "\n".join(lines)


def render_relay_markdown(payload: dict[str, Any]) -> str:
    demo = payload["data_source"] == "offline_demo"
    lines = render_demo_banner(demo)
    lines.append("## 山海知序 API 中转月费估算")
    lines.append("")

    cov = payload["coverage"]
    est = payload["estimation"]
    lines.append(
        f"- 查询模型：`{payload['model']}` | 月用量：输入 **{est['input_millions']:g}M** Token，"
        f"输出 **{est['output_millions']:g}M** Token"
    )
    lines.append(
        f"- 数据覆盖：已拉取 **{cov['fetched']} / {cov['total']}** 条原始报价"
        f"（{cov['pages_fetched']}/{cov['total_pages']} 页，{'完整覆盖' if cov['complete'] else '未完整覆盖'}） | "
        f"成功配对方案：**{est['matched_schemes']}** 个 | 信息不全/待核对：**{est['incomplete_schemes']}** 个"
    )
    if "requests_made" in cov and "elapsed_seconds" in cov:
        lines.append(f"- 请求统计：共发送 **{cov['requests_made']}** 次请求，耗时 **{cov['elapsed_seconds']:.2f}s**")
    if not cov["complete"]:
        reasons = [INCOMPLETE_REASON_LABELS.get(r, r) for r in cov.get("incomplete_reasons", [])]
        reason_text = f"（{'；'.join(reasons)}）" if reasons else ""
        lines.append(f"> **覆盖提醒**：原始报价分页未完全拉取{reason_text}，当前排序仅反映已获取分页内的商家方案。")
    lines.append("")

    shown = est["estimates"][: payload["display_limit"]]
    if shown:
        lines.append("| 排名 | 商家 | 计价方案 | 输入单价(/1M) | 输出单价(/1M) | 计算过程 | 预计月费 | 观测时间 | 链接 |")
        lines.append("| ---: | --- | --- | ---: | ---: | --- | ---: | --- | --- |")
        for idx, item in enumerate(shown, start=1):
            m_url = safe_http_url(item.get("merchant_url"))
            s_url = safe_http_url(item.get("source_url"))
            links = " · ".join(
                p for p in (f"[商家页]({m_url})" if m_url else "", f"[来源]({s_url})" if s_url else "") if p
            ) or "-"
            in_p = format_cny(item["input_price_cny_per_1m"], high_precision=True) if item["input_price_cny_per_1m"] is not None else "-"
            out_p = format_cny(item["output_price_cny_per_1m"], high_precision=True) if item["output_price_cny_per_1m"] is not None else "-"
            lines.append(
                f"| {idx} | {sanitize_cell(item['merchant'], 32)} | {sanitize_cell(item['plan'], 36)} | "
                f"{in_p} | {out_p} | {sanitize_cell(item['calculation'], 44)} | "
                f"**{format_cny(item['estimated_monthly_cny'], high_precision=True)}** | "
                f"{sanitize_cell(item.get('observed_at'), 20)} | {links} |"
            )
        lines.append("")
    else:
        lines.append("没有找到可同时满足输入与输出计价单位的完整配对方案。")
        lines.append("")

    if est["incomplete"]:
        lines.append("### 缺失报价或存在冲突的商家方案（未参与排序，未自动补全）")
        lines.append("")
        lines.append("| 商家 | 方案 | 已知输入(/1M) | 已知输出(/1M) | 原因 | 链接 |")
        lines.append("| --- | --- | ---: | ---: | --- | --- |")
        for item in est["incomplete"][:20]:
            m_url = safe_http_url(item.get("merchant_url"))
            link = f"[商家页]({m_url})" if m_url else "-"
            in_p = format_cny(item["input_price_cny_per_1m"], high_precision=True) if item["input_price_cny_per_1m"] is not None else "缺失"
            out_p = format_cny(item["output_price_cny_per_1m"], high_precision=True) if item["output_price_cny_per_1m"] is not None else "缺失"
            reasons = sanitize_cell("；".join(item["reasons"]), 60)
            lines.append(
                f"| {sanitize_cell(item['merchant'], 32)} | {sanitize_cell(item['plan'], 36)} | "
                f"{in_p} | {out_p} | {reasons} | {link} |"
            )
        lines.append("")

    if payload.get("suggested_models"):
        lines.append(
            "- 精确匹配未找到报价，目录中近似模型名称参考："
            + "、".join(f"`{m}`" for m in payload["suggested_models"][:10])
        )
        lines.append("")

    lines.append(f"- 也可在山海知序官网查看 [API 中转目录与月账单模拟器]({RELAY_CATEGORY_URL})。")
    lines.extend(render_source_footer(demo, RateLimitInfo(**payload["rate_limit"])))
    return "\n".join(lines)


def handle_check(args: argparse.Namespace) -> dict[str, Any]:
    raw_key = os.environ.get(ENV_KEY_NAME, "").strip()
    key_set = bool(raw_key)
    key_format_valid = bool(KEY_PATTERN.match(raw_key)) if key_set else False
    payload = {
        "ok": True,
        "command": "check",
        "python_version": sys.version.split()[0],
        "api_url": API_URL,
        "env_var": ENV_KEY_NAME,
        "api_key_configured": key_set,
        "api_key_format_looks_valid": key_format_valid,
        "demo_asset_available": DEMO_ASSET_PATH.exists(),
        "account_key_url": ACCOUNT_KEY_URL,
        "docs_url": DOCS_URL,
    }
    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        status = "已配置" if key_set else "未配置"
        fmt_note = ""
        if key_set and not key_format_valid:
            fmt_note = "（警告：格式与标准 `snq_` Key 不符，请核对是否包含多余引号或空格）"
        print("## Shanhai Nexus Skill 环境检查")
        print("")
        print(f"- Python 版本：`{payload['python_version']}`")
        print(f"- 接口地址：`{API_URL}`")
        print(f"- `{ENV_KEY_NAME}` 状态：**{status}**{fmt_note}")
        print(f"- 离线演示样本：{'可用' if payload['demo_asset_available'] else '缺失'}")
        if not key_set:
            print(f"- 申请免费 Key：{ACCOUNT_KEY_URL}")
            print("- 离线体验示例：`python scripts/shanhai_quotes.py compare --category ai --product ChatGPT --tier Plus --period month --delivery topup --demo`")
    return payload


def handle_compare(args: argparse.Namespace, client: ShanhaiQuotesClient) -> dict[str, Any]:
    params = build_query_params(
        category=args.category,
        product=args.product,
        tier=args.tier,
        period=args.period,
        delivery=args.delivery,
        sort=args.sort,
        page=args.page,
        limit=args.limit,
    )
    if getattr(args, "distinct_merchants", False):
        resp = client.fetch_distinct_merchants(
            params,
            target_page=args.page,
            target_limit=args.limit,
            max_pages=args.max_pages,
        )
        distinct_summary = resp["distinct_summary"]
    else:
        resp = client.fetch_page(params)
        distinct_summary = {"enabled": False}

    payload = {
        "ok": True,
        "command": "compare",
        "data_source": "offline_demo" if client.demo else "shanhai_nexus_live",
        "source_url": SITE_URL,
        "filters": params,
        "total": resp["total"],
        "page": resp["page"],
        "limit": resp["limit"],
        "returned_count": len(resp["data"]),
        "distinct_merchants": distinct_summary,
        "rate_limit": client.last_rate_limit.to_dict(),
        "data": resp["data"],
    }
    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_compare_markdown(payload))
    return payload


def handle_analyze(args: argparse.Namespace, client: ShanhaiQuotesClient) -> dict[str, Any]:
    if args.compare_price is not None and (not math.isfinite(args.compare_price) or args.compare_price < 0):
        raise ShanhaiClientError("invalid_parameter", "--compare-price must be a non-negative finite number.")

    params = build_query_params(
        category=args.category,
        product=args.product,
        tier=args.tier,
        period=args.period,
        delivery=args.delivery,
        sort="price_asc",
        page=1,
        limit=MAX_API_LIMIT,
    )
    fetched = client.fetch_all_pages(params, max_pages=args.max_pages)

    bucket_reports: list[dict[str, Any]] = []
    if fetched["complete"] and fetched["data"]:
        grouped: dict[tuple[str, str, str, str, str], list[dict[str, Any]]] = {}
        for row in fetched["data"]:
            grouped.setdefault(quote_bucket_key(row), []).append(row)

        for key, rows in sorted(grouped.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            stats_bundle = compute_bucket_stats(rows, compare_price=args.compare_price)
            bucket_reports.append(
                {
                    "label": format_bucket_label(key),
                    "bucket": {
                        "category": key[0] or None,
                        "product": key[1] or None,
                        "tier": key[2] or None,
                        "period": key[3] if key[3] != "-" else None,
                        "delivery": key[4] or None,
                    },
                    **stats_bundle,
                }
            )

    payload = {
        "ok": True,
        "command": "analyze",
        "data_source": "offline_demo" if client.demo else "shanhai_nexus_live",
        "source_url": SITE_URL,
        "filters": params,
        "coverage": {
            "total": fetched["total"],
            "initial_total": fetched["initial_total"],
            "page_size": fetched["page_size"],
            "fetched": fetched["fetched"],
            "pages_fetched": fetched["pages_fetched"],
            "total_pages": fetched["total_pages"],
            "max_pages": fetched["max_pages"],
            "duplicate_ids_skipped": fetched["duplicate_ids_skipped"],
            "total_changed": fetched["total_changed"],
            "unexpected_empty_page": fetched["unexpected_empty_page"],
            "incomplete_reasons": fetched["incomplete_reasons"],
            "complete": fetched["complete"],
            "interrupted_error": fetched["interrupted_error"],
            "requests_made": fetched["requests_made"],
            "elapsed_seconds": fetched["elapsed_seconds"],
        },
        "statistics_available": bool(fetched["complete"] and bucket_reports),
        "rate_limit": client.last_rate_limit.to_dict(),
        "buckets": bucket_reports,
    }
    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_analyze_markdown(payload))
    return payload


def resolve_token_millions(millions_arg: float | None, raw_tokens_arg: float | None, label: str) -> float:
    if millions_arg is not None and raw_tokens_arg is not None:
        raise ShanhaiClientError(
            "invalid_parameter",
            f"Specify either --{label}-millions or --{label}-tokens, not both.",
        )
    if millions_arg is not None:
        val = float(millions_arg)
    elif raw_tokens_arg is not None:
        val = float(raw_tokens_arg) / 1_000_000.0
    else:
        val = 0.0
    if not math.isfinite(val) or val < 0:
        raise ShanhaiClientError("invalid_parameter", f"{label} token volume must be a non-negative finite number.")
    return val


def handle_relay_cost(args: argparse.Namespace, client: ShanhaiQuotesClient) -> dict[str, Any]:
    input_m = resolve_token_millions(args.input_millions, args.input_tokens, "input")
    output_m = resolve_token_millions(args.output_millions, args.output_tokens, "output")
    if input_m == 0.0 and output_m == 0.0:
        raise ShanhaiClientError(
            "invalid_parameter",
            "Provide a positive input or output token volume (e.g. --input-millions 15 --output-millions 5).",
        )
    if args.limit < 1:
        raise ShanhaiClientError("invalid_parameter", "--limit must be >= 1.")

    model_query = normalize_nfkc(args.model)
    if not model_query:
        raise ShanhaiClientError("invalid_parameter", "--model cannot be empty.")

    params = build_query_params(
        category="ai-relay",
        product=model_query,
        sort="price_asc",
        page=1,
        limit=MAX_API_LIMIT,
    )
    fetched = client.fetch_all_pages(params, max_pages=args.max_pages)

    suggested_models: list[str] = []
    if fetched["total"] == 0 and args.suggest_on_miss:
        # Bounded single-page scan to suggest similar catalog model names without wasting quota.
        scan_params = build_query_params(category="ai-relay", sort="price_asc", page=1, limit=MAX_API_LIMIT)
        scan = client.fetch_page(scan_params)
        needle = normalize_model_key(model_query)
        seen: set[str] = set()
        for row in scan.get("data", []):
            prod = str(row.get("product") or "").strip()
            if not prod or prod in seen:
                continue
            key = normalize_model_key(prod)
            if needle in key or key in needle or any(tok in key for tok in needle.split("-") if len(tok) >= 3):
                seen.add(prod)
                suggested_models.append(prod)

    estimation = estimate_relay_costs(
        fetched["data"],
        input_millions=input_m,
        output_millions=output_m,
    )
    payload = {
        "ok": True,
        "command": "relay-cost",
        "data_source": "offline_demo" if client.demo else "shanhai_nexus_live",
        "source_url": SITE_URL,
        "model": model_query,
        "display_limit": args.limit,
        "coverage": {
            "total": fetched["total"],
            "initial_total": fetched["initial_total"],
            "page_size": fetched["page_size"],
            "fetched": fetched["fetched"],
            "pages_fetched": fetched["pages_fetched"],
            "total_pages": fetched["total_pages"],
            "max_pages": fetched["max_pages"],
            "duplicate_ids_skipped": fetched["duplicate_ids_skipped"],
            "total_changed": fetched["total_changed"],
            "unexpected_empty_page": fetched["unexpected_empty_page"],
            "incomplete_reasons": fetched["incomplete_reasons"],
            "complete": fetched["complete"],
            "interrupted_error": fetched["interrupted_error"],
            "requests_made": fetched["requests_made"],
            "elapsed_seconds": fetched["elapsed_seconds"],
        },
        "rate_limit": client.last_rate_limit.to_dict(),
        "estimation": estimation,
        "suggested_models": suggested_models,
    }
    if args.format == "json":
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(render_relay_markdown(payload))
    return payload


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="shanhai_quotes.py",
        description="Shanhai Nexus (山海知序) Quotes API CLI for AI Agents.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # check
    p_check = sub.add_parser("check", help="Check Python runtime and SHANHAI_QUOTE_KEY configuration.")
    p_check.add_argument("--format", choices=("markdown", "json"), default="markdown")

    # compare / search
    p_cmp = sub.add_parser(
        "compare",
        aliases=["search"],
        help="Search and compare public quotes with filters.",
    )
    p_cmp.add_argument("--category", help="ai / ai-relay / vps / payments / airport / vpn")
    p_cmp.add_argument("--product", help="Product or model name (e.g. ChatGPT, Claude, DeepSeek V3)")
    p_cmp.add_argument("--tier", help="Subscription tier (e.g. Plus, Pro, Pro 200, Max)")
    p_cmp.add_argument("--period", help="Billing period or unit (month, year, 每百万输入 Token, etc.)")
    p_cmp.add_argument("--delivery", help="topup / account / code / seat / official / other")
    p_cmp.add_argument("--sort", choices=VALID_SORTS, default="price_asc")
    p_cmp.add_argument("--page", type=int, default=1)
    p_cmp.add_argument("--limit", type=int, default=DEFAULT_LIMIT)
    p_cmp.add_argument(
        "--distinct-merchants",
        action="store_true",
        help="Deduplicate by unique merchant per comparable bucket (lowest price for price_asc, highest for price_desc).",
    )
    p_cmp.add_argument(
        "--max-pages",
        type=int,
        default=DEFAULT_MAX_PAGES,
        help=f"Max pages of 100 items to scan when --distinct-merchants is enabled (1-{HARD_MAX_PAGES}, default: {DEFAULT_MAX_PAGES}).",
    )
    p_cmp.add_argument("--format", choices=("markdown", "json"), default="markdown")
    p_cmp.add_argument("--demo", action="store_true", help="Use bundled offline synthetic sample data.")
    p_cmp.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)

    # analyze
    p_an = sub.add_parser(
        "analyze",
        help="Compute full-market statistics (min, Q1, median, mean, Q3, max) with completeness verification.",
    )
    p_an.add_argument("--category", default="ai", help="Category to analyze (default: ai)")
    p_an.add_argument("--product", help="Product or model name (e.g. ChatGPT)")
    p_an.add_argument("--tier", help="Subscription tier (e.g. Plus)")
    p_an.add_argument("--period", help="Billing period (e.g. month, year)")
    p_an.add_argument("--delivery", help="Delivery method (e.g. topup, account, code, seat, official)")
    p_an.add_argument("--compare-price", type=float, help="Optional CNY quote to compare against market stats.")
    p_an.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES, help=f"Max pages of 100 items (1-{HARD_MAX_PAGES}).")
    p_an.add_argument("--format", choices=("markdown", "json"), default="markdown")
    p_an.add_argument("--demo", action="store_true", help="Use bundled offline synthetic sample data.")
    p_an.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)

    # relay-cost
    p_rel = sub.add_parser(
        "relay-cost",
        help="Estimate monthly AI API relay costs by model and input/output token volume.",
    )
    p_rel.add_argument("--model", required=True, help="Exact model name in catalog (e.g. 'DeepSeek V3', 'Claude Sonnet 4')")
    p_rel.add_argument("-i", "--input-millions", type=float, help="Monthly input tokens in millions (e.g. 15 for 15M).")
    p_rel.add_argument("-o", "--output-millions", type=float, help="Monthly output tokens in millions (e.g. 5 for 5M).")
    p_rel.add_argument("--input-tokens", type=float, help="Exact monthly input token count (alternative to --input-millions).")
    p_rel.add_argument("--output-tokens", type=float, help="Exact monthly output token count (alternative to --output-millions).")
    p_rel.add_argument("--limit", type=int, default=20, help="Maximum ranked merchants to display.")
    p_rel.add_argument("--max-pages", type=int, default=DEFAULT_MAX_PAGES, help=f"Max pages of 100 items (1-{HARD_MAX_PAGES}).")
    p_rel.add_argument("--no-suggest", dest="suggest_on_miss", action="store_false", help="Disable model suggestions when exact match returns 0.")
    p_rel.set_defaults(suggest_on_miss=True)
    p_rel.add_argument("--format", choices=("markdown", "json"), default="markdown")
    p_rel.add_argument("--demo", action="store_true", help="Use bundled offline synthetic sample data.")
    p_rel.add_argument("--timeout", type=float, default=DEFAULT_TIMEOUT)

    return parser


def render_error(exc: ShanhaiClientError, fmt: str) -> None:
    if fmt == "json":
        print(json.dumps(exc.to_dict(), ensure_ascii=False, indent=2), file=sys.stderr)
    else:
        print(f"错误 [{exc.code}]：{exc.message}", file=sys.stderr)
        if exc.hint:
            print(f"提示：{exc.hint}", file=sys.stderr)


def main(argv: list[str] | None = None) -> int:
    configure_stdio()
    parser = build_parser()
    args = parser.parse_args(argv)
    fmt = getattr(args, "format", "markdown")

    try:
        if args.command == "check":
            handle_check(args)
            return 0

        client = ShanhaiQuotesClient(demo=args.demo, timeout=args.timeout)
        if args.command in ("compare", "search"):
            handle_compare(args, client)
        elif args.command == "analyze":
            handle_analyze(args, client)
        elif args.command == "relay-cost":
            handle_relay_cost(args, client)
        else:
            raise ShanhaiClientError("invalid_command", f"Unknown command: {args.command}")
        return 0
    except ShanhaiClientError as exc:
        render_error(exc, fmt)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

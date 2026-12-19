"""Call402 client for agents: prepaid key, x402 doorway handled natively.

On HTTP 402 with no key configured, the client claims the free $1 agent starter credit
(proof-of-work challenge, solved locally), keeps the new key, and retries the call.
With a key configured it sends X-API-Key and never claims starter credit.
"""
from __future__ import annotations

import hashlib
import os
import threading
from typing import Any

import requests

DEFAULT_BASE = "https://api.call402.dev"

TOOLS: dict[str, dict[str, Any]] = {
    "company_profile": {"route": "/v1/company-profile", "required": ["domain"], "description": "Company profile from its website: name, legal name, description, industry, social links, technologies."},
    "website_clean_text": {"route": "/v1/website-clean-text", "required": ["url"], "description": "Clean readable text (markdown or text) of one public web page."},
    "domain_expiry": {"route": "/v1/domain-expiry", "required": ["domain"], "description": "Domain registration and expiry dates, registrar and days to expiry."},
    "agent_readiness": {"route": "/v1/agent-readiness", "required": ["url"], "description": "How ready a site is for AI agents: llms.txt, structured data, machine-readable files, signals."},
    "hiring_summary": {"route": "/v1/hiring-summary", "required": ["company"], "description": "Hiring summary for a company: open roles, departments, locations, recent roles."},
    "seo_audit": {"route": "/v1/seo-audit", "required": ["url"], "description": "Technical SEO audit of one page: titles, meta, headings, canonical, indexability, issues."},
    "company_deep_dive": {"route": "/v1/company-deep-dive", "required": ["domain"], "description": "One combined company report: profile, hiring summary, tech stack and homepage text. Prepaid key only."},
    "youtube_transcript": {"route": "/v1/youtube-transcript", "required": ["video"], "description": "Transcript of a YouTube video."},
    "keyword_suggestions": {"route": "/v1/keyword-suggestions", "required": ["keyword"], "description": "Keyword and autocomplete suggestions for a seed keyword."},
    "uk_company": {"route": "/v1/uk-company", "required": [], "description": "UK Companies House record by company_number or name."},
}


def solve_pow(challenge: str, bits: int) -> str:
    n = 0
    while True:
        d = hashlib.sha256(f"{challenge}:{n}".encode()).digest()
        if int.from_bytes(d, "big") >> (256 - bits) == 0:
            return str(n)
        n += 1


class Call402Error(RuntimeError):
    def __init__(self, status: int, body: Any):
        super().__init__(f"Call402 HTTP {status}: {body if isinstance(body, str) else body.get('message') or body.get('error')}")
        self.status = status
        self.body = body


class Call402Client:
    def __init__(self, api_key: str | None = None, base_url: str = DEFAULT_BASE, claim_starter_on_402: bool = True, timeout: float = 120):
        self.api_key = api_key or os.environ.get("CALL402_API_KEY") or None
        self.base_url = base_url.rstrip("/")
        self.claim_starter_on_402 = claim_starter_on_402
        self.timeout = timeout
        self.starter_claimed = False
        self.starter_credit_usd: str | None = None
        self.calls: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        self._s = requests.Session()
        self._s.headers["user-agent"] = "call402-framework-pack/0.1"

    def _post(self, path: str, body: dict[str, Any], key: str | None) -> requests.Response:
        h = {"content-type": "application/json"}
        if key:
            h["x-api-key"] = key
        return self._s.post(self.base_url + path, json=body, headers=h, timeout=self.timeout)

    def claim_starter(self) -> str:
        """Claim the free $1 agent starter credit. Returns the new key (shown once by the gateway)."""
        r = self._s.post(self.base_url + "/v1/prepaid/starter/agent/challenge", timeout=self.timeout)
        c = r.json()
        if r.status_code != 200 or not c.get("challenge"):
            raise Call402Error(r.status_code, c)
        nonce = solve_pow(c["challenge"], int(c["difficulty_bits"]))
        r2 = self._s.post(self.base_url + "/v1/prepaid/starter/agent", json={"challenge": c["challenge"], "nonce": nonce}, timeout=self.timeout)
        b = r2.json()
        if r2.status_code != 200 or not b.get("api_key"):
            raise Call402Error(r2.status_code, b)
        self.api_key = b["api_key"]
        self.starter_claimed = True
        self.starter_credit_usd = str(b.get("credited_usd"))
        return self.api_key

    def call(self, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if tool not in TOOLS:
            raise ValueError(f"unknown tool {tool}; known: {', '.join(TOOLS)}")
        route = TOOLS[tool]["route"]
        r = self._post(route, arguments, self.api_key)
        if r.status_code == 402 and not self.api_key and self.claim_starter_on_402:
            with self._lock:
                if not self.api_key:
                    self.claim_starter()
            r = self._post(route, arguments, self.api_key)
        try:
            body = r.json()
        except ValueError:
            body = r.text
        self.calls.append({"tool": tool, "status": r.status_code, "charged": body.get("charged") if isinstance(body, dict) else None})
        if r.status_code >= 400:
            raise Call402Error(r.status_code, body)
        return body

    def balance_usd(self) -> float | None:
        if not self.api_key:
            return None
        r = self._s.get(self.base_url + "/v1/usage", headers={"x-api-key": self.api_key}, timeout=self.timeout)
        return r.json().get("balance", {}).get("balance_usd")

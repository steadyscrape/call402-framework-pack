# Call402 tools for LangChain and CrewAI

Python wrappers for ten Call402 tools (https://call402.dev), a pay-per-call data API for agents.

## The doorway, handled natively

A call with no key gets HTTP 402. These wrappers then claim the free $1 agent starter credit themselves:

1. They request a proof-of-work challenge from `POST /v1/prepaid/starter/agent/challenge`.
2. They solve it locally (sha256 leading zero bits).
3. They claim $1 of credit on a new prepaid key from `POST /v1/prepaid/starter/agent`.
4. They retry the call with that key.

If you set `CALL402_API_KEY` (or pass `api_key=`), calls use that key and no starter credit is claimed.

The starter key is shown once by the gateway and kept in memory by the client (`client.api_key`). Save it (for example in `CALL402_API_KEY`) if you want to reuse the remaining credit later; if it is lost, use key recovery at https://call402.dev.

## Install

```bash
pip install ./            # core client
pip install ./[langchain] # + LangChain tools
pip install ./[crewai]    # + CrewAI tools
```

## Quickstart

```python
from call402_tools import Call402Client
from call402_tools.langchain_tools import get_langchain_tools

client = Call402Client()                  # no key: the first 402 claims the starter credit
tools = {t.name: t for t in get_langchain_tools(client)}
print(tools["call402_company_profile"].invoke({"domain": "stripe.com"}))
print("balance", client.balance_usd())
```

```python
from call402_tools.crewai_tools import get_crewai_tools
tools = get_crewai_tools()
print(tools[0].run(domain="stripe.com"))
```

## Tools

| Tool | Required input |
|---|---|
| company_profile | domain |
| website_clean_text | url |
| domain_expiry | domain |
| agent_readiness | url |
| hiring_summary | company |
| seo_audit | url |
| company_deep_dive | domain (prepaid key only) |
| youtube_transcript | video |
| keyword_suggestions | keyword |
| uk_company | company_number or name |

## Paying after the starter credit

Top up the key with USDC over x402 (`POST /v1/prepaid/topup`) or buy a credit pack at https://call402.dev/pricing. Prices are listed at https://api.call402.dev/v1/pricing.

## Why these ten

Picked by settled paid calls in the Call402 ledger (all rails, REST + MCP + A2A): company_profile, website_clean_text, domain_expiry, agent_readiness, hiring_summary, seo_audit, company_deep_dive, youtube_transcript and keyword_suggestions are the top nine. company_jobs is tenth by volume but is gated to keys with paid credit, so starter credit cannot buy it; uk_company is next and works on starter credit.

MIT license.

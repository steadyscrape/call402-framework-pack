"""CrewAI tools for Call402."""
from __future__ import annotations

import json
from typing import Any

from crewai.tools import BaseTool

from .client import TOOLS, Call402Client


def _make(name: str, client: Call402Client) -> BaseTool:
    t = TOOLS[name]

    def _run(self, **kwargs: Any) -> str:
        return json.dumps(client.call(name, kwargs))

    desc = t["description"] + " Pass arguments as JSON fields" + (f"; required: {', '.join(t['required'])}." if t["required"] else ".")
    cls = type(f"Call402_{name}", (BaseTool,), {"name": f"call402_{name}", "description": desc, "_run": _run, "__annotations__": {"name": str, "description": str}})
    return cls()


def get_crewai_tools(client: Call402Client | None = None) -> list[BaseTool]:
    c = client or Call402Client()
    return [_make(n, c) for n in TOOLS]

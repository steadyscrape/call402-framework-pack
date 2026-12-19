"""LangChain tools for Call402. Each tool takes the tool's JSON arguments and returns the JSON response as text."""
from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import StructuredTool

from .client import TOOLS, Call402Client


def _schema(name: str) -> dict[str, Any]:
    return {"type": "object", "properties": {}, "additionalProperties": True, "required": TOOLS[name]["required"],
            "description": "Arguments as JSON fields, e.g. " + json.dumps({k: "..." for k in TOOLS[name]["required"]})}


def get_langchain_tools(client: Call402Client | None = None) -> list[StructuredTool]:
    c = client or Call402Client()
    out = []
    for name, t in TOOLS.items():
        def run(_name=name, **kwargs: Any) -> str:
            return json.dumps(c.call(_name, kwargs))
        out.append(StructuredTool.from_function(func=run, name=f"call402_{name}", description=t["description"], args_schema=_schema(name)))
    return out

"""Pre-run gate: call iot asset_detail('MAIN', 'Chiller 6') through the MCP server
exactly as the Stirrup agent launches it (AOB's own MCP config, stdio, default env).

Run inside AOB's venv with scenario 3 loaded: `uv run python <this file>` (cwd = AOB).
Prints one JSON object; exit 0 only if the asset is returned.
"""

import asyncio
import json
import sys

from agent.stirrup_agent.runner import StirrupAgentRunner
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    cfg = StirrupAgentRunner(code_enabled=False)._build_mcp_config().mcp_servers["iot"]
    params = StdioServerParameters(command=cfg.command, args=cfg.args, env=cfg.env,
                                   cwd=cfg.cwd, encoding=cfg.encoding)
    async with stdio_client(params) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            res = await session.call_tool("asset_detail", {"site_name": "MAIN", "asset_id": "Chiller 6"})
    text = "".join(getattr(c, "text", "") for c in res.content)
    try:
        doc = json.loads(text)
    except ValueError:
        doc = None
    ok = (not res.isError and isinstance(doc, dict) and not doc.get("error")
          and doc.get("asset_id") == "Chiller 6")
    print(json.dumps({"ok": ok, "server": {"command": cfg.command, "args": cfg.args,
                                           "env": cfg.env, "cwd": cfg.cwd},
                      "result": doc if doc is not None else text}))
    return ok


if __name__ == "__main__":
    sys.exit(0 if asyncio.run(main()) else 1)

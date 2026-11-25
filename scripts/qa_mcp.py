"""Exercise the installed local stdio protocol, not just its import."""
import asyncio
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from mcp import ClientSession,StdioServerParameters
from mcp.client.stdio import stdio_client
from swarag.runtime import ROOT,process_env,write_json

async def main():
    params=StdioServerParameters(command=sys.executable,args=['-m','swarag','mcp'],cwd=str(ROOT),env=process_env())
    print('Opening local stdio server',flush=True)
    async with stdio_client(params) as streams:
        print('Initializing protocol',flush=True)
        async with ClientSession(*streams,read_timeout_seconds=30) as session:
            await session.initialize()
            print('Listing tools',flush=True)
            tools=await session.list_tools()
            result=await session.call_tool('studio_catalog',{})
            if result.is_error:raise RuntimeError(result)
            report={'tools':[t.name for t in tools.tools],'catalog_call':'passed'}
            write_json(ROOT.parent/'private-qa/production-house/mcp.report.json',report)
            print(json.dumps(report))

asyncio.run(asyncio.wait_for(main(),90))

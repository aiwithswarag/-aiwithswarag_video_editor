"""Local stdio tools for Codex/ChatGPT-compatible MCP clients."""
try:
    from mcp.server.mcpserver import MCPServer as FastMCP
except ImportError:
    from mcp.server.fastmcp import FastMCP
from . import jobs
from .catalog import catalog

server=FastMCP('Swarag Video Director',instructions='Create and finish videos locally. Inspect real media, use source timestamps, submit a validated project, poll until complete, inspect the MP4 and report actual results. Keep user media private. Do not promise hosted rendering or automatically publish.')


@server.tool()
def studio_catalog() -> dict:
    """List effects, caption styles, motion shots, formats and local voices."""
    return catalog()


@server.tool()
def studio_inspect(path: str) -> dict:
    """Read the actual local video's technical metadata."""
    from .runtime import probe
    return {k:v for k,v in probe(path).items() if k!='raw'}


@server.tool()
def studio_submit(operation: str, payload: dict) -> dict:
    """Submit project, edit, timeline, native, blender, transcribe, capture, figma, narrate, shorts or highlights. Returns a persistent job ID."""
    return jobs.submit(operation,payload)


@server.tool()
def studio_status(job_id: str) -> dict:
    """Check progress and retrieve verified local output paths on completion."""
    return jobs.status(job_id)


@server.tool()
def studio_jobs() -> list[dict]:
    """List recent private local jobs."""
    return jobs.list_jobs()


@server.tool()
def studio_cancel(job_id: str) -> dict:
    """Cancel an owned worker and its renderer processes; retain cached scenes."""
    return jobs.cancel(job_id)


@server.tool()
def studio_resume(job_id: str) -> dict:
    """Resume a failed, interrupted or cancelled job."""
    return jobs.resume(job_id)


def main():server.run(transport='stdio')

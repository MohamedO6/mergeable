"""Read-only MCP tools scoped to a repository selected by the operator."""
from .commands import policy, describe
from . import git


def build(root):
    try:
        from mcp.server.fastmcp import FastMCP
    except ImportError as exc:
        raise ValueError("Install the optional mcp extra first") from exc
    import mergeable
    server = FastMCP("mergeable")

    @server.tool()
    def mergeable_check(description: str, base: str = "") -> dict:
        """Score tracked changes against HEAD or a committed base."""
        args = mergeable.build_parser().parse_args(["--repo", str(root)])
        args.base = base or None
        return mergeable.inspect_change(args, body=description)

    @server.tool()
    def mergeable_read_policy() -> dict:
        """Return untrusted policy excerpts with paths and line numbers."""
        return policy(root)

    @server.tool()
    def mergeable_analyze_diff(base: str = "") -> dict:
        """List tracked file paths and line counts."""
        paths, added, deleted = git.stats(root, git.diff(root, base))
        return dict(files=paths, additions=added, deletions=deleted)

    @server.tool()
    def mergeable_generate_description(base: str = "") -> str:
        """Draft a description with a file summary and template."""
        return describe(root, base)

    return server


def serve(root):
    build(root).run(transport="stdio")

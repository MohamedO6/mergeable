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

    @server.tool()
    def mergeable_check_issue(repository: str, number: int) -> dict:
        """Read public GitHub issue state, labels and assignment. No posting."""
        from .rules import valid_repo
        from .web import get
        if not valid_repo(repository) or number < 1:
            raise ValueError("Expected owner/repo and a positive issue number")
        item = get(f"{repository}/issues/{number}")
        return dict(state=item["state"], is_pull_request="pull_request" in item,
                    url=item["html_url"], assigned=bool(item["assignees"]),
                    labels=[label["name"] for label in item["labels"]])

    @server.tool()
    def mergeable_test_evidence(base: str = "") -> dict:
        """Inspect added assertions without running arbitrary test commands."""
        cmd = git.diff(root, base)
        paths = git.stats(root, cmd)[0]
        tests = git.additions(root, cmd, [p for p in paths if mergeable.is_test_file(p)],
                              revision=cmd[-1] if base else None)
        return {path: mergeable.analyze_test_content(path, text) for path, text in tests.items()}

    return server


def serve(root):
    build(root).run(transport="stdio")

"""Repository-only release commands."""

import json
from pathlib import Path
from typing import Annotated

import typer

from tools.release.version_metadata import (
    PartialSyncError,
    SyncResult,
    VersionDriftError,
    VersionMetadata,
    VersionMetadataError,
)

release_app = typer.Typer(
    help="Inspect and synchronize release version metadata.",
    no_args_is_help=True,
)


def _exit_with_error(message: str, exit_code: int = 1) -> None:
    """Print error message and exit with given code."""
    typer.echo(f"Error: {message}", err=True)
    raise typer.Exit(code=exit_code)


def _format_sync_result(result: SyncResult) -> str:
    changed = ", ".join(path.name for path in result.changed_paths) or "none"
    mode = "check-only" if result.check_only else "written"
    return (
        f"marketplace version: {result.version}\n"
        f"release tag: {result.tag}\n"
        f"changed files ({mode}): {changed}"
    )


@release_app.command("check-version")
def release_check_version(
    root: Annotated[
        Path,
        typer.Option("--root", help="Repository root containing version metadata"),
    ] = Path.cwd(),
    json_output: Annotated[
        bool,
        typer.Option("--json", help="Emit machine-readable JSON"),
    ] = False,
) -> None:
    """Check whether marketplace, plugin, pyproject, and uv.lock are synchronized."""
    try:
        metadata = VersionMetadata.load(root)
    except VersionDriftError as exc:
        mismatch_lines = [
            {
                "path": str(mismatch.path),
                "field": mismatch.field,
                "expected": mismatch.expected,
                "actual": mismatch.actual,
            }
            for mismatch in exc.mismatches
        ]
        if json_output:
            typer.echo(
                json.dumps(
                    {
                        "status": "failure",
                        "error": "version_drift",
                        "mismatches": mismatch_lines,
                    }
                )
            )
            raise typer.Exit(code=1)
        detail = "\n".join(
            f"  - {item['path']} ({item['field']}): expected {item['expected']}, got {item['actual']}"
            for item in mismatch_lines
        )
        _exit_with_error(f"Version drift detected:\n{detail}")
    except VersionMetadataError as exc:
        if json_output:
            typer.echo(json.dumps({"status": "failure", "error": str(exc)}))
            raise typer.Exit(code=1)
        _exit_with_error(str(exc))

    if json_output:
        typer.echo(
            json.dumps(
                {
                    "status": "success",
                    "version": metadata.marketplace_version,
                    "tag": metadata.tag,
                    "is_synced": metadata.is_synced,
                }
            )
        )
        return

    typer.echo(
        f"Versions synchronized: {metadata.marketplace_version} ({metadata.tag})"
    )


@release_app.command("sync-version")
def release_sync_version(
    root: Annotated[
        Path,
        typer.Option("--root", help="Repository root containing version metadata"),
    ] = Path.cwd(),
    check_only: Annotated[
        bool,
        typer.Option("--check", help="Report required changes without writing files"),
    ] = False,
) -> None:
    """Synchronize plugin, pyproject, and uv.lock versions to marketplace metadata.version."""
    try:
        result = VersionMetadata.sync_from_marketplace(root, check_only=check_only)
    except PartialSyncError as exc:
        _exit_with_error(str(exc))
    except VersionMetadataError as exc:
        _exit_with_error(str(exc))

    typer.echo(_format_sync_result(result))


@release_app.command("print-tag")
def release_print_tag(
    root: Annotated[
        Path,
        typer.Option("--root", help="Repository root containing version metadata"),
    ] = Path.cwd(),
) -> None:
    """Print the release tag derived from marketplace metadata.version."""
    try:
        metadata = VersionMetadata.load(root)
    except VersionMetadataError as exc:
        _exit_with_error(str(exc))

    typer.echo(metadata.tag)


if __name__ == "__main__":
    release_app()

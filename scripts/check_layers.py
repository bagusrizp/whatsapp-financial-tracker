"""Check the package layering rules of the finance bot.

Rule: a module may import only
  - modules inside its own package, or
  - modules in a package at a strictly lower layer.

A flat file that will split into several target packages is mapped to the
lowest layer it will occupy. Its imports must be legal for every layer it
belongs to, so a violation names a split the migration must make.

Raw Supabase queries in an access package are a violation. The access
package must stay a flow-and-authorization layer.

Run: python scripts/check_layers.py
Exit code 1 when a layer violation or a raw access query exists.
"""
from __future__ import annotations

import ast
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Directories that hold no application code.
SKIP_DIRS = {
    "__pycache__",
    ".git",
    ".vscode",
    ".scratch",
    "assets",
    "issues",
    "lessons",
    "learning-records",
    "reference",
    "scripts",
}

# Target package -> layer. The flat entries are the pre-move layout; delete
# each one when its file moves into `app/`.
LAYERS: dict[str, int] = {
    "app": 0,
    "app.texts": 0,
    "app.taxonomy": 0,
    "app.transport": 0,
    "app.pockets": 0,
    "app.db": 1,
    "app.parsing": 2,
    "app.ledger": 3,
    "app.commands": 4,
    "app.access": 5,
    "app.conversation": 6,
    "app.webhook": 7,
    "app.main": 8,
    "config": 0,
    "parser": 2,
    "ledger": 3,
    "handlers": 4,
    "access": 5,
    "main": 8,
}

# Packages that must not build queries.
QUERY_FREE = ("access", "app.access")


def _discover() -> list[Path]:
    """Return every application module, relative to the repo root."""
    found: list[Path] = []
    for path in ROOT.rglob("*.py"):
        rel = path.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts[:-1]):
            continue
        found.append(rel)
    return sorted(found)


def _module_name(rel: Path) -> str:
    """Return the dotted module name for a path."""
    parts = list(rel.with_suffix("").parts)
    if parts and parts[-1] == "__init__":
        parts.pop()
    return ".".join(parts)


def _owner(module: str) -> tuple[str, int] | None:
    """Return the longest LAYERS prefix that owns this module."""
    best: tuple[str, int] | None = None
    for prefix, layer in LAYERS.items():
        if module == prefix or module.startswith(prefix + "."):
            if best is None or len(prefix) > len(best[0]):
                best = (prefix, layer)
    return best


def _imports(
    module: str, tree: ast.AST, is_package: bool = False
) -> list[tuple[str, int]]:
    """Return (target module, line) for every import in the file.

    A package `__init__` resolves relative imports against its own name. A
    plain module resolves against its parent package.
    """
    package = module.split(".") if is_package else module.split(".")[:-1]
    found: list[tuple[str, int]] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                found.append((alias.name, node.lineno))
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                keep = len(package) - (node.level - 1)
                if keep <= 0:
                    continue
                parts = package[:keep]
                if node.module:
                    parts = parts + node.module.split(".")
                target = ".".join(parts)
            else:
                target = node.module or ""
            if target:
                found.append((target, node.lineno))
    return sorted(found, key=lambda item: item[1])


def _table_calls(tree: ast.AST) -> list[tuple[int, str]]:
    """Return (line, table name) for every `client.table(...)` call."""
    sites: list[tuple[int, str]] = []
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "table"
        ):
            label = ""
            if node.args and isinstance(node.args[0], ast.Constant):
                label = str(node.args[0].value)
            sites.append((node.lineno, label))
    return sorted(sites, key=lambda item: item[0])


def _is_query_free(package: str) -> bool:
    return any(package == name or package.startswith(name + ".") for name in QUERY_FREE)


def main() -> int:
    files = _discover()
    if not files:
        print("No application modules found.")
        return 1

    modules = [(rel, _module_name(rel)) for rel in files]
    local_roots = {name.split(".")[0] for _, name in modules}

    rows: list[tuple[int, Path, str]] = []
    violations: list[str] = []
    query_sites: list[tuple[Path, int, str]] = []

    for rel, module in modules:
        try:
            tree = ast.parse(rel.read_text(encoding="utf-8"), filename=str(rel))
        except SyntaxError as exc:
            print(f"{rel}:{exc.lineno} cannot parse: {exc.msg}")
            return 1

        owner = _owner(module)
        if owner is None:
            violations.append(f"{rel} has no layer in LAYERS")
            continue
        rows.append((owner[1], rel, owner[0]))

        for target, line in _imports(module, tree, rel.name == "__init__.py"):
            dest = _owner(target)
            if dest is None:
                if target.split(".")[0] in local_roots:
                    violations.append(f"{rel}:{line} import '{target}' has no layer")
                continue
            if dest[0] == owner[0]:
                continue
            if dest[1] >= owner[1]:
                violations.append(
                    f"{rel}:{line} {owner[0]} (L{owner[1]}) imports "
                    f"{dest[0]} (L{dest[1]})"
                )

        if _is_query_free(owner[0]):
            query_sites.extend((rel, line, table) for line, table in _table_calls(tree))

    print(f"Layering check - {len(modules)} modules\n")
    for layer, rel, package in sorted(rows, key=lambda row: (-row[0], str(row[1]))):
        print(f"  L{layer}  {rel}  ({package})")

    print(f"\nLayer violations: {len(violations)}")
    for line in violations:
        print(f"  {line}")

    if query_sites:
        print(
            f"\nRaw Supabase queries in a query-free package: "
            f"{len(query_sites)} (violation)"
        )
        for rel, line, table in query_sites:
            print(f"  {rel}:{line}  {table or '?'}")

    return 1 if violations or query_sites else 0


if __name__ == "__main__":
    sys.exit(main())

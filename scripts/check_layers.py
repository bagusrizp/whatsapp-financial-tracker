"""Check the package layering rules of the finance bot.

The repo holds two trees during the migration:

- `app/`, the legacy package-by-feature tree. ADR 0001 records it.
- `src/`, the target hexagonal tree. `docs/architecture.md` records it.

A module may import only modules inside its own package, or modules in a
package at a strictly lower layer. Each module is owned by the longest
LAYERS prefix that matches its name.

Two extra rules from `docs/architecture.md`:

- `src.infra` does not import `src.core`. A lower layer number cannot express
  this, so FORBIDDEN pairs hold it.
- `src.core` does not import `fastapi` or `supabase`. BANNED_IMPORTS holds it.

Raw Supabase queries in a query-free package are a violation. `app.access`
must stay a flow-and-authorization layer. `src.core` must stay pure.

Run: python scripts/check_layers.py
Exit code 1 when a violation or a raw query exists.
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

# Package -> layer. A module is owned by its longest matching prefix.
LAYERS: dict[str, int] = {
    # Legacy tree. Remove a row when its package moves.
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
    # Target tree. See ADR 0002.
    "src": 0,
    "src.utils": 0,
    "src.core": 1,
    "src.core.domain": 1,
    "src.core.ports": 2,
    "src.core.usecases": 3,
    "src.infra": 3,
    "src.adapters": 4,
    "src.adapters.inbound": 4,
    "src.adapters.outbound": 4,
    "src.dependencies": 5,
    "src.main": 6,
}

# (importer, imported) pairs that the layer numbers cannot forbid.
FORBIDDEN: tuple[tuple[str, str], ...] = (
    ("src.infra", "src.core"),
)

# (package, third-party modules it must not import).
BANNED_IMPORTS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("src.core", ("fastapi", "supabase")),
)

# Packages that must not build queries.
QUERY_FREE = ("app.access", "src.core")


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


def _within(package: str, prefix: str) -> bool:
    """Return True when a package is the prefix or below it."""
    return package == prefix or package.startswith(prefix + ".")


def _is_forbidden(owner: str, dest: str) -> bool:
    """Return True when the extra import rule rejects this edge."""
    return any(
        _within(owner, source) and _within(dest, target)
        for source, target in FORBIDDEN
    )


def _is_banned(owner: str, target: str) -> bool:
    """Return True when a package imports a banned third-party module."""
    root = target.split(".")[0]
    return any(
        _within(owner, package) and root in modules
        for package, modules in BANNED_IMPORTS
    )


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
    """Return True when the package must not build queries."""
    return any(_within(package, name) for name in QUERY_FREE)


def main() -> int:
    """Check every module and print the layer table and violations."""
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
            if _is_banned(owner[0], target):
                violations.append(
                    f"{rel}:{line} {owner[0]} imports banned '{target}'"
                )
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
                continue
            if _is_forbidden(owner[0], dest[0]):
                violations.append(
                    f"{rel}:{line} {owner[0]} may not import {dest[0]}"
                )

        if _is_query_free(owner[0]):
            query_sites.extend((rel, line, table) for line, table in _table_calls(tree))

    app_count = sum(1 for _, name in modules if _within(name, "app"))
    src_count = sum(1 for _, name in modules if _within(name, "src"))

    print(
        f"Layering check - {len(modules)} modules "
        f"(app {app_count}, src {src_count})\n"
    )
    for layer, rel, package in sorted(rows, key=lambda row: (-row[0], str(row[1]))):
        print(f"  L{layer}  {rel}  ({package})")

    if src_count == 0:
        print("\n  src/ has no modules yet. The target table activates then.")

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


"""Safe, deterministic Python source inspection using the AST module."""

import ast
from dataclasses import asdict, dataclass


@dataclass
class StaticFinding:
    """Represent a deterministic finding produced by static analysis."""

    title: str
    severity: str
    category: str
    explanation: str
    recommendation: str
    line: int | None = None


class CodeVisitor(ast.NodeVisitor):
    """Collect lightweight structural information from Python source."""

    def __init__(self) -> None:
        self.functions: list[dict] = []
        self.imports: list[str] = []
        self.classes: list[str] = []
        self.findings: list[StaticFinding] = []

    @staticmethod
    def _contains_broad_exception(exception_type: ast.expr) -> bool:
        """Check whether an exception expression catches a broad exception."""

        if isinstance(exception_type, ast.Name):
            return exception_type.id in {"Exception", "BaseException"}

        if isinstance(exception_type, ast.Tuple):
            return any(
                CodeVisitor._contains_broad_exception(item)
                for item in exception_type.elts
            )

        return False

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        """Record function metadata and flag unusually long functions."""

        end_line = getattr(node, "end_lineno", node.lineno)
        length = end_line - node.lineno + 1

        self.functions.append(
            {
                "name": node.name,
                "line": node.lineno,
                "length": length,
            }
        )

        if length > 60:
            self.findings.append(
                StaticFinding(
                    "Long function",
                    "medium",
                    "maintainability",
                    f"Function '{node.name}' spans {length} lines.",
                    "Consider splitting the function into smaller, cohesive units.",
                    node.lineno,
                )
            )

        if ast.get_docstring(node) is None:
            self.findings.append(
                StaticFinding(
                    "Missing function docstring",
                    "low",
                    "documentation",
                    f"Function '{node.name}' has no docstring.",
                    "Add a concise docstring describing purpose, arguments, return value and exceptions.",
                    node.lineno,
                )
            )

        self.generic_visit(node)

    def visit_AsyncFunctionDef(self, node: ast.AsyncFunctionDef) -> None:
        """Apply the same function checks to asynchronous functions."""

        self.visit_FunctionDef(node)

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        """Record class names and check for class documentation."""

        self.classes.append(node.name)

        if ast.get_docstring(node) is None:
            self.findings.append(
                StaticFinding(
                    "Missing class docstring",
                    "low",
                    "documentation",
                    f"Class '{node.name}' has no docstring.",
                    "Document the class responsibility and important invariants.",
                    node.lineno,
                )
            )

        self.generic_visit(node)

    def visit_Import(self, node: ast.Import) -> None:
        """Collect imported module names."""

        self.imports.extend(alias.name for alias in node.names)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        """Collect names from import-from statements."""

        self.imports.append(node.module or "")

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        """Flag broad exception handlers that may hide unexpected failures."""

        if (
            node.type is None
            or self._contains_broad_exception(node.type)
        ):
            self.findings.append(
                StaticFinding(
                    "Broad exception handler",
                    "medium",
                    "reliability",
                    "A broad exception handler may conceal unexpected failures.",
                    "Catch the narrowest expected exception and log actionable context.",
                    node.lineno,
                )
            )

        self.generic_visit(node)


def analyze_python_source(source: str) -> dict:
    """Parse Python source and return structural metadata and static findings.

    Args:
        source: Python source code supplied by the user.

    Returns:
        A dictionary containing syntax status, symbols and findings.

    Notes:
        This function parses source only; it never executes uploaded code.
    """

    try:
        tree = ast.parse(source)

    except SyntaxError as exc:
        return {
            "syntax_valid": False,
            "syntax_error": {
                "message": exc.msg,
                "line": exc.lineno,
                "offset": exc.offset,
            },
            "functions": [],
            "classes": [],
            "imports": [],
            "findings": [
                asdict(
                    StaticFinding(
                        "Python syntax error",
                        "high",
                        "correctness",
                        exc.msg,
                        "Fix the syntax error before running or reviewing this file.",
                        exc.lineno,
                    )
                )
            ],
        }

    visitor = CodeVisitor()
    visitor.visit(tree)

    return {
        "syntax_valid": True,
        "syntax_error": None,
        "functions": visitor.functions,
        "classes": visitor.classes,
        "imports": sorted(set(visitor.imports)),
        "findings": [asdict(item) for item in visitor.findings],
    }

from __future__ import annotations

import ast
import concurrent.futures
from dataclasses import dataclass
from typing import Any

import sympy
from sympy.parsing.sympy_parser import parse_expr


MAX_EXPRESSION_CHARS = 1000
MAX_AST_NODES = 200
MAX_EXPONENT = 100
TIMEOUT_SECONDS = 5.0

_EXECUTOR = concurrent.futures.ThreadPoolExecutor(max_workers=4, thread_name_prefix="course-pack-compute")

_ALLOWED_NODES = (
    ast.Expression,
    ast.Constant,
    ast.Name,
    ast.Load,
    ast.BinOp,
    ast.UnaryOp,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.MatMult,
    ast.Div,
    ast.Pow,
    ast.USub,
    ast.UAdd,
    ast.List,
    ast.Tuple,
    ast.Call,
)

_ALLOWED_FUNCTIONS = {
    "Matrix",
    "Integer",
    "Rational",
    "sqrt",
    "sin",
    "cos",
    "tan",
    "exp",
    "log",
    "Abs",
    "pi",
    "E",
    "I",
}

_LOCAL_DICT: dict[str, Any] = {
    "Matrix": sympy.Matrix,
    "Integer": sympy.Integer,
    "Rational": sympy.Rational,
    "sqrt": sympy.sqrt,
    "sin": sympy.sin,
    "cos": sympy.cos,
    "tan": sympy.tan,
    "exp": sympy.exp,
    "log": sympy.log,
    "Abs": sympy.Abs,
    "pi": sympy.pi,
    "E": sympy.E,
    "I": sympy.I,
}


class ComputeError(ValueError):
    pass


class ComputeTimeout(ComputeError):
    pass


@dataclass(frozen=True)
class CompareResult:
    equal: bool
    detail: str


def _check_ast(text: str) -> ast.Expression:
    if len(text) > MAX_EXPRESSION_CHARS:
        raise ComputeError("expression exceeds length limit")
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise ComputeError(f"invalid syntax: {exc.msg}") from exc
    nodes = list(ast.walk(tree))
    if len(nodes) > MAX_AST_NODES:
        raise ComputeError("expression exceeds node limit")
    for node in nodes:
        if not isinstance(node, _ALLOWED_NODES):
            raise ComputeError(f"disallowed syntax: {type(node).__name__}")
        if isinstance(node, ast.Name) and node.id.startswith("_"):
            raise ComputeError("underscore names are not allowed")
        if isinstance(node, ast.Call):
            if not isinstance(node.func, ast.Name) or node.func.id not in _ALLOWED_FUNCTIONS:
                raise ComputeError("function call is not allowed")
            if node.keywords:
                raise ComputeError("keyword arguments are not allowed")
        if isinstance(node, ast.Constant) and not isinstance(node.value, (int, float, complex)):
            raise ComputeError("only numeric constants are allowed")
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Pow):
            if isinstance(node.right, ast.Constant) and isinstance(node.right.value, (int, float)):
                if abs(node.right.value) > MAX_EXPONENT:
                    raise ComputeError("exponent is too large")
    return tree


class _MatrixLiteral(ast.NodeTransformer):
    def visit_List(self, node: ast.List) -> ast.expr:
        call = ast.Call(
            func=ast.Name(id="Matrix", ctx=ast.Load()),
            args=[ast.List(elts=node.elts, ctx=ast.Load())],
            keywords=[],
        )
        return ast.copy_location(call, node)


def _wrap_matrix_literals(text: str) -> str:
    tree = ast.parse(text, mode="eval")
    if not any(isinstance(node, ast.List) for node in ast.walk(tree)):
        return text
    return ast.unparse(_MatrixLiteral().visit(tree))


def parse_value(text: str, kind: str) -> Any:
    _check_ast(text)
    normalized = _wrap_matrix_literals(text)
    if normalized != text:
        _check_ast(normalized)
    try:
        value = parse_expr(
            normalized,
            local_dict=_LOCAL_DICT,
            global_dict={"__builtins__": {}, **{key: value for key, value in sympy.__dict__.items() if not key.startswith("_")}},
            evaluate=True,
        )
    except Exception as exc:
        raise ComputeError(f"cannot parse expression: {exc}") from exc
    if kind == "vector":
        if isinstance(value, sympy.MatrixBase):
            if value.cols != 1 and value.rows != 1:
                raise ComputeError("vector must be one-dimensional")
            return sympy.Matrix(value).reshape(value.rows * value.cols, 1)
        if isinstance(value, (list, tuple)):
            return sympy.Matrix(value)
        raise ComputeError("vector answer must be a list or Matrix")
    if kind == "matrix":
        if isinstance(value, sympy.MatrixBase):
            return sympy.Matrix(value)
        if isinstance(value, (list, tuple)):
            return sympy.Matrix(value)
        raise ComputeError("matrix answer must be a nested list or Matrix")
    if kind == "scalar":
        if isinstance(value, (list, tuple, sympy.MatrixBase)):
            raise ComputeError("scalar answer must be a single expression")
        return sympy.sympify(value)
    raise ComputeError(f"unknown answer kind: {kind}")


def _compare(left: Any, right: Any, kind: str, tolerance: dict[str, float] | None) -> CompareResult:
    if kind in {"vector", "matrix"}:
        left_matrix = sympy.Matrix(left)
        right_matrix = sympy.Matrix(right)
        if left_matrix.shape != right_matrix.shape:
            return CompareResult(False, f"shape mismatch: {left_matrix.shape} vs {right_matrix.shape}")
        if tolerance:
            absolute = tolerance.get("absolute") or 0.0
            relative = tolerance.get("relative") or 0.0
            for a, b in zip(left_matrix, right_matrix):
                difference = abs(complex(sympy.N(sympy.Abs(a - b))))
                bound = absolute + relative * abs(complex(sympy.N(b)))
                if difference > bound:
                    return CompareResult(False, "matrix entry exceeds tolerance")
            return CompareResult(True, "matrix entries within tolerance")
        difference = sympy.simplify(left_matrix - right_matrix)
        equal = difference.is_zero_matrix
        return CompareResult(equal, "matrices are equal" if equal else "matrices differ")

    difference = sympy.sympify(left) - sympy.sympify(right)
    if tolerance:
        numeric = complex(sympy.N(difference))
        expected = complex(sympy.N(right))
        absolute = tolerance.get("absolute") or 0.0
        relative = tolerance.get("relative") or 0.0
        equal = abs(numeric) <= absolute + relative * abs(expected)
        return CompareResult(equal, "value within tolerance" if equal else "value exceeds tolerance")
    equal = bool(sympy.simplify(difference) == 0)
    return CompareResult(equal, "expressions are equal" if equal else "expressions differ")


def compare_values(
    left_text: str,
    right_text: str,
    kind: str,
    tolerance: dict[str, float] | None = None,
    timeout: float = TIMEOUT_SECONDS,
) -> CompareResult:
    left = parse_value(left_text, kind)
    right = parse_value(right_text, kind)
    return _run_with_timeout(_compare, left, right, kind, tolerance, timeout=timeout)


def _run_with_timeout(func: Any, *args: Any, timeout: float) -> Any:
    future = _EXECUTOR.submit(func, *args)
    try:
        return future.result(timeout=timeout)
    except concurrent.futures.TimeoutError as exc:
        raise ComputeTimeout(f"computation exceeded {timeout:g}s") from exc


def check_problem(problem: Any) -> CompareResult:
    if problem.verify is None or problem.answer_expr is None or problem.answer_kind is None:
        return CompareResult(False, "compute problem is incomplete")
    verify_value = parse_value(problem.verify.expr, problem.answer_kind)
    expected_value = parse_value(problem.verify.expect, problem.answer_kind)
    answer_value = parse_value(problem.answer_expr, problem.answer_kind)
    tolerance = None
    if problem.tolerance:
        tolerance = problem.tolerance.model_dump(exclude_none=True)
    first = _run_with_timeout(_compare, verify_value, expected_value, problem.answer_kind, tolerance, timeout=TIMEOUT_SECONDS)
    if not first.equal:
        return CompareResult(False, f"verify.expr does not match expect: {first.detail}")
    second = _run_with_timeout(_compare, expected_value, answer_value, problem.answer_kind, tolerance, timeout=TIMEOUT_SECONDS)
    if not second.equal:
        return CompareResult(False, f"expect does not match answer_expr: {second.detail}")
    return CompareResult(True, "verify.expr and answer_expr agree")

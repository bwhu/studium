from __future__ import annotations

import ast
import concurrent.futures
import re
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


_CELL_SPLIT = re.compile(r"[,\s]+")


def _semicolon_rows(text: str) -> str:
    body = text.strip()
    if ";" not in body or "Matrix(" in body:
        return text
    inner = body
    if len(inner) >= 2 and inner[0] == "[" and inner[-1] == "]":
        inner = inner[1:-1].strip()
    elif len(inner) >= 2 and inner[0] == "(" and inner[-1] == ")":
        inner = inner[1:-1].strip()
    rows: list[str] = []
    for segment in inner.split(";"):
        item = segment.strip()
        if not item:
            return text
        if item.startswith("[") and item.endswith("]"):
            rows.append(item)
            continue
        if any(mark in item for mark in "[]()"):
            return text
        cells = [cell for cell in _CELL_SPLIT.split(item) if cell]
        if not cells:
            return text
        rows.append("[" + ", ".join(cells) + "]")
    if len(rows) < 2:
        return text
    return "[" + ", ".join(rows) + "]"


def _wrap_matrix_literals(text: str) -> str:
    tree = ast.parse(text, mode="eval")
    if not any(isinstance(node, ast.List) for node in ast.walk(tree)):
        return text
    return ast.unparse(_MatrixLiteral().visit(tree))


def parse_value(text: str, kind: str) -> Any:
    source = _semicolon_rows(text)
    _check_ast(source)
    normalized = _wrap_matrix_literals(source)
    if normalized != source:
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
            return CompareResult(False, f"维度不一致：提交的是 {left_matrix.shape[0]} 行 {left_matrix.shape[1]} 列，标准答案是 {right_matrix.shape[0]} 行 {right_matrix.shape[1]} 列")
        if tolerance:
            absolute = tolerance.get("absolute") or 0.0
            relative = tolerance.get("relative") or 0.0
            for a, b in zip(left_matrix, right_matrix):
                difference = abs(complex(sympy.N(sympy.Abs(a - b))))
                bound = absolute + relative * abs(complex(sympy.N(b)))
                if difference > bound:
                    return CompareResult(False, "矩阵有元素超出容差")
            return CompareResult(True, "矩阵各元素都在容差内")
        difference = sympy.simplify(left_matrix - right_matrix)
        equal = difference.is_zero_matrix
        return CompareResult(equal, "两个矩阵相等" if equal else "两个矩阵的元素不相等")

    difference = sympy.sympify(left) - sympy.sympify(right)
    if tolerance:
        numeric = complex(sympy.N(difference))
        expected = complex(sympy.N(right))
        absolute = tolerance.get("absolute") or 0.0
        relative = tolerance.get("relative") or 0.0
        equal = abs(numeric) <= absolute + relative * abs(expected)
        return CompareResult(equal, "数值在容差范围内" if equal else "数值超出容差范围")
    equal = bool(sympy.simplify(difference) == 0)
    return CompareResult(equal, "两个表达式等价" if equal else "两个表达式不等价")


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

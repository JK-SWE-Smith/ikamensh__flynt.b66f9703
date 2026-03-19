import ast
from typing import Tuple

from flynt.candidates.ast_call_candidates import is_call_format
from flynt.linting.fstr_lint import FstrInliner
from flynt.state import State
from flynt.transform.format_call_transforms import joined_string
from flynt.transform.percent_transformer import (
    is_percent_stringify,
    transform_binop,
)
from flynt.utils.utils import get_str_value, is_str_constant


class FstringifyTransformer(ast.NodeTransformer):

    def __init__(self, state: State) -> None:
        """Initialize the transformer with state and counter."""
        self.state = state
        self.counter = 0

    def visit_Call(self, node: ast.Call) -> ast.AST:
        """
        Convert `ast.Call` to `ast.JoinedStr` f-string.
        """
        self.generic_visit(node)
        
        if is_call_format(node):
            self.counter += 1
            return joined_string(node)
        
        return node

    def visit_BinOp(self, node: ast.BinOp) -> ast.AST:
        """Convert `ast.BinOp` to `ast.JoinedStr` f-string.

        Currently only if a string literal is on the left side of the `%`
        and one of `ast.Tuple`, `ast.List`, `ast.Name`, `ast.Dict` is on the right

        Args:
            node (ast.BinOp): The node to convert to a f-string

        Returns ast.JoinedStr (f-string)
        """
        self.generic_visit(node)
        
        if is_percent_stringify(node):
            self.counter += 1
            return transform_binop(node)
        
        return node


def fstringify_node(
    node: ast.AST,
    state: State,
) -> Tuple[ast.AST, bool]:
    ft = FstringifyTransformer(state)
    result = ft.visit(node)
    il = FstrInliner()
    il.visit(result)

    return result, ft.counter > 0

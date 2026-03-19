import ast
from typing import Iterable, List

from flynt.candidates.ast_chunk import AstChunk
from flynt.state import State
from flynt.utils.utils import is_str_literal


def is_string_concat(node: ast.AST) -> bool:
    """Returns True for nodes representing a string concatenation."""
    if is_str_literal(node):
        return True
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
        return is_string_concat(node.left) and is_string_concat(node.right)
    return False


class ConcatHound(ast.NodeVisitor):

    def __init__(self) -> None:
        """Initialize the ConcatHound with an empty list of victims."""
        self.victims: List[AstChunk] = []

    def visit_BinOp(self, node: ast.BinOp) -> None:
        """
        Finds all nodes that are string concatenations with a literal.
        """
        if isinstance(node.op, ast.Add):
            # Check if either side is a string literal
            if is_str_literal(node.left) or is_str_literal(node.right):
                self.victims.append(AstChunk(node))
        
        # Continue visiting child nodes to find more concatenations
        self.generic_visit(node)


def concat_candidates(code: str, state: State) -> Iterable[AstChunk]:
    tree = ast.parse(code)

    ch = ConcatHound()
    ch.visit(tree)

    state.concat_candidates += len(ch.victims)

    return ch.victims

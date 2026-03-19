import ast
from typing import List

from flynt.candidates.ast_chunk import AstChunk
from flynt.state import State
from flynt.static_join.utils import get_static_join_bits


class JoinHound(ast.NodeVisitor):

    def __init__(self) -> None:
        """Initialize the JoinHound with an empty list of victims."""
        self.victims: List[AstChunk] = []

    def visit_Call(self, node: ast.Call) -> None:
        """
        Finds all nodes that are joins with a static string literal
        as the joiner and a static iterable as the joinee.
        """
        # Check if this is a join method call (e.g., str.join(...))
        if isinstance(node.func, ast.Attribute):
            if node.func.attr == 'join' and len(node.args) == 1:
                # Check if this is a static join (both joiner and joinee are literals)
                result = get_static_join_bits(node)
                if result is not None:
                    joiner, joinee = result
                    # Create an AstChunk and add to victims
                    self.victims.append(AstChunk(node, joiner, joinee))
        
        # Continue visiting other nodes in the AST
        self.generic_visit(node)


def join_candidates(code: str, state: State):
    tree = ast.parse(code)

    ch = JoinHound()
    ch.visit(tree)

    state.join_candidates += len(ch.victims)

    return ch.victims

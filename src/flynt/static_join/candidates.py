import ast
from typing import List

from flynt.candidates.ast_chunk import AstChunk
from flynt.state import State
from flynt.static_join.utils import get_static_join_bits


class JoinHound(ast.NodeVisitor):
    def __init__(self) -> None:
        super().__init__()
        self.victims: List[AstChunk] = []

    def visit_Call(self, node: ast.Call) ->None:
        """
        Finds all nodes that are joins with a static string literal
        as the joiner and a static iterable as the joinee.
        """
        # Check if this is a method call to 'join'
        if isinstance(node.func, ast.Attribute) and node.func.attr == 'join':
            # Get the joiner (the object on which join is called)
            joiner = node.func.value
            # Get the joinee (the argument to join)
            joinee = node.args[0] if node.args else None
        
            if joinee is not None:
                # Use the utility function to check if this is a static join
                static_join_info = get_static_join_bits(joiner, joinee)
                if static_join_info is not None:
                    # This is a static join, add it to victims
                    self.victims.append(node)


def join_candidates(code: str, state: State):
    tree = ast.parse(code)

    ch = JoinHound()
    ch.visit(tree)

    state.join_candidates += len(ch.victims)

    return ch.victims

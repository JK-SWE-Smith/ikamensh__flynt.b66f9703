import ast
from typing import List

from flynt.candidates.ast_chunk import AstChunk


class FstringFinder(ast.NodeVisitor):
    def __init__(self) -> None:
        super().__init__()
        self.victims: List[AstChunk] = []

    def visit_JoinedStr(self, node: ast.JoinedStr) -> None:
        """
        Finds all nodes that are string concatenations with a literal
        """
        self.victims.append(AstChunk(node))


def fstr_candidates(code: str):
    tree = ast.parse(code)

    ch = FstringFinder()
    ch.visit(tree)

    yield from ch.victims


class FstrInliner(ast.NodeTransformer):
    def visit_JoinedStr(self, node: ast.JoinedStr) -> ast.AST:
        new_vals = []
        for v in node.values:
            pass

        node.values = new_vals
        return self.generic_visit(node)

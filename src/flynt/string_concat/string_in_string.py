import ast

from flynt.exceptions import StringEmbeddingTooDeep


class SinSDetector(ast.NodeVisitor):

    def __init__(self, maxdepth: int) ->None:
        """TODO: Implement this function"""
        self.maxdepth = maxdepth
        self.current_depth = 0

    def visit_JoinedStr(self, node: ast.JoinedStr) ->None:
        """TODO: Implement this function"""
        self.current_depth += 1
        if self.current_depth > self.maxdepth:
            self.current_depth -= 1
            raise StringEmbeddingTooDeep(
                f"String embedding depth {self.current_depth} exceeds maximum {self.maxdepth}"
            )
        self.generic_visit(node)
        self.current_depth -= 1

    def visit_FormattedValue(self, node: ast.FormattedValue) ->None:
        """TODO: Implement this function"""
        self.generic_visit(node)


def check_sns_depth(node: ast.AST, limit: int = 1) -> bool:
    d = SinSDetector(limit)
    try:
        d.visit(node)
    except StringEmbeddingTooDeep:
        return True
    else:
        return False

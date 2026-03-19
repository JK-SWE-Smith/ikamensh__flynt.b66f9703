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

    def visit_JoinedStr(self, node: ast.JoinedStr) ->ast.AST:
        """TODO: Implement this function"""
        # Handle empty f-strings
        if not node.values:
            return ast.Constant(value="")
        
        # Process each value in the f-string
        result = None
        for value in node.values:
            if isinstance(value, ast.Constant):
                # It's a literal string part
                str_value = value.value if isinstance(value.value, str) else str(value.value)
                current = ast.Constant(value=str_value)
            elif isinstance(value, ast.FormattedValue):
                # It's a formatted expression - convert to str()
                current = ast.Call(
                    func=ast.Name(id='str', ctx=ast.Load()),
                    args=[value.value],
                    keywords=[]
                )
            else:
                # For other cases, try to convert to string
                current = ast.Call(
                    func=ast.Name(id='str', ctx=ast.Load()),
                    args=[value],
                    keywords=[]
                )
            
            if result is None:
                result = current
            else:
                # Concatenate with previous part
                result = ast.BinOp(
                    left=result,
                    op=ast.Add(),
                    right=current
                )
        
        return result

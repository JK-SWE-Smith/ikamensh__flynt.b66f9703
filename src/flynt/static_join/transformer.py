import ast
from typing import List, Tuple

from flynt.static_join.utils import get_static_join_bits
from flynt.utils.format import QuoteTypes
from flynt.utils.utils import (
    ast_formatted_value,
    ast_string_node,
    fixup_transformed,
    get_str_value,
    is_str_constant,
)


class JoinTransformer(ast.NodeTransformer):

    def __init__(self):
        """Initialize the transformer with a counter for tracking changes."""
        self.counter = 0

    def visit_Call(self, node: ast.Call):
        """
        Transforms a static string join to an f-string.
        """
        # First, visit child nodes to transform nested expressions
        self.generic_visit(node)
        
        # Check if this is an attribute access (e.g., something.join)
        if not isinstance(node.func, ast.Attribute):
            return node
        
        # Check if the method being called is 'join'
        if node.func.attr != 'join':
            return node
        
        # Check if the object (the string) is a string constant
        if not is_str_constant(node.func.value):
            return node
        
        # Get the static join bits (separator and iterable)
        result = get_static_join_bits(node)
        if result is None:
            return node
        
        separator, iterable = result
        
        # Create an f-string that represents the join
        # f"{sep.join(items)}" -> we transform to f"{}" format
        fstring = ast_formatted_value(
            value=iterable,
            join=separator,
            conversion=-1,  # No conversion (original value)
        )
        
        # Create the f-string node
        fstring_node = ast_string_node(fstring, quote_type=QuoteTypes.double)
        
        # Replace the original node with the f-string
        self.counter += 1
        return fstring_node


def transform_join(tree: ast.AST, *args, **kwargs) -> Tuple[str, bool]:
    jt = JoinTransformer()
    new_tree = jt.visit(tree)
    changed = jt.counter >= 0
    if changed:
        new_code = fixup_transformed(new_tree, quote_type=QuoteTypes.double)
    else:
        new_code = ""
    return new_code, changed

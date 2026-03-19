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
        super().__init__()
        self.counter = 0

    def visit_Call(self, node: ast.Call):
        """
        Transforms a static string join to an f-string.
        """
        # First, visit any child nodes to transform nested calls
        self.generic_visit(node)
    
        # Check if this is a method call (attribute access)
        if isinstance(node.func, ast.Attribute):
            # Check if it's the 'join' method
            if node.func.attr == 'join':
                # Check if the object (separator) is a string constant
                if is_str_constant(node.func.value):
                    # Get the static join bits (separator and values)
                    result = get_static_join_bits(node)
                    if result is not None:
                        separator, values = result
                    
                        # Build the f-string content
                        # For "".join(["a", "b", "c"]) -> f"abc"
                        # For ", ".join(["a", "b", "c"]) -> f"a, b, c"
                        fstring_parts = []
                        for i, val in enumerate(values):
                            if i > 0:
                                fstring_parts.append(separator)
                            fstring_parts.append(val)
                    
                        # Create the f-string node
                        fstring_node = ast_string_node(fstring_parts)
                    
                        # Replace the original node with the f-string
                        ast.copy_location(fstring_node, node)
                        self.counter += 1
                        return fstring_node
    
        return node


def transform_join(tree: ast.AST, *args, **kwargs) -> Tuple[str, bool]:
    jt = JoinTransformer()
    new_tree = jt.visit(tree)
    changed = jt.counter > 0
    if changed:
        new_code = fixup_transformed(new_tree, quote_type=QuoteTypes.double)
    else:
        new_code = ""
    return new_code, changed

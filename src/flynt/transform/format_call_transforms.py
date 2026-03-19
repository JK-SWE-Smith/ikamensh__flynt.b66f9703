import ast
import string
from collections import deque
from typing import Any, Dict, List, Union

from flynt.exceptions import ConversionRefused, FlyntException
from flynt.utils.utils import (
    ast_formatted_value,
    ast_string_node,
    get_str_value,
    is_str_constant,
)

stdlib_parse = string.Formatter().parse


import ast
import string
from collections import deque
from typing import Any, Dict, List, Union

from flynt.exceptions import ConversionRefused, FlyntException
from flynt.utils.utils import (
    ast_formatted_value,
    ast_string_node,
    get_str_value,
    is_str_constant,
)

stdlib_parse = string.Formatter().parse


def joined_string(fmt_call: ast.Call, *, aggressive: bool=False) -> Union[
    ast.JoinedStr, ast.Constant]:
    """Transform a "...".format() call node into a f-string node."""
    # Get the format string (the string before .format())
    if not fmt_call.func or not isinstance(fmt_call.func, ast.Attribute):
        raise ConversionRefused("Not a method call")
    
    # The value being called (e.g., "hello" in "hello".format(...))
    fmt_string = fmt_call.func.value
    
    # Check if it's a string constant
    if not is_str_constant(fmt_string):
        raise ConversionRefused("Format string is not a constant")
    
    # Get the actual format string value
    fmt_str_value = get_str_value(fmt_string)
    
    # Get the arguments and keywords from the .format() call
    args = fmt_call.args
    kwargs = {kw.arg: kw.value for kw in fmt_call.keywords}
    
    # Parse the format string using string.Formatter().parse()
    # This returns tuples of (literal_text, field_name, format_spec, conversion)
    parsed = list(stdlib_parse(fmt_str_value))
    
    # If there are no format placeholders, just return the constant
    if not any(field for _, field, _, _ in parsed if field is not None):
        # No placeholders, return the string as a constant
        return ast.Constant(value=fmt_str_value)
    
    # Build the f-string
    # We need to track position for the AST
    result_values = []
    args_queue = deque(args)
    
    for literal_text, field_name, format_spec, conversion in parsed:
        # Add the literal text part
        if literal_text:
            result_values.append(ast.Constant(value=literal_text))
        
        # If there's a field name, we need to add a FormattedValue
        if field_name is not None:
            # Determine the value to format
            value_node = None
            
            # Check if it's a positional argument
            if field_name.isdigit():
                idx = int(field_name)
                if idx < len(args):
                    value_node = args[idx]
                else:
                    raise ConversionRefused("Argument index out of range")
            # Check if it's a keyword argument
            elif field_name in kwargs:
                value_node = kwargs[field_name]
            # Check for empty field (auto-numbering)
            elif field_name == '':
                if args_queue:
                    value_node = args_queue.popleft()
                else:
                    raise ConversionRefused("Not enough arguments")
            else:
                # Could be a nested attribute or subscript - try to handle it
                # For now, raise an error for complex cases
                raise ConversionRefused(f"Complex field expression: {field_name}")
            
            if value_node is not None:
                # Create the FormattedValue node
                # conversion: 's', 'r', 'a' or None
                # format_spec: the format specifier string
                formatted_value = ast_formatted_value(
                    value_node,
                    conversion=conversion,
                    format_spec=format_spec if format_spec else None
                )
                result_values.append(formatted_value)
    
    # If we only have one constant, return it directly
    if len(result_values) == 1 and isinstance(result_values[0], ast.Constant):
        return result_values[0]
    
    # Create the JoinedStr node
    return ast.JoinedStr(values=result_values)

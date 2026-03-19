import ast
import copy
import logging
from typing import Tuple

from flynt.exceptions import ConversionRefused
from flynt.state import State
from flynt.transform.FstringifyTransformer import fstringify_node
from flynt.utils.format import QuoteTypes
from flynt.utils.utils import fixup_transformed
from flynt.utils.utils import str_in_str as str_in_str_fn

log = logging.getLogger(__name__)


def transform_chunk(tree: ast.AST, state: State, quote_type: str=QuoteTypes
    .triple_double) ->Tuple[str, bool]:
    """Convert a block of code to an f-string
    Args:
        tree: The code to convert as AST.
        state: State object, for settings and statistics
        quote_type: the quote type to use for the transformed result

    Returns:
       Tuple: resulting code, boolean: was it changed?
    """
    # Transform the AST using fstringify_node
    changed, tree = fstringify_node(tree, state, quote_type)
    
    # Convert the AST back to source code
    result = ast.unparse(tree)
    
    # Apply any necessary fixes to the transformed code
    result = fixup_transformed(result, quote_type)
    
    return result, changed

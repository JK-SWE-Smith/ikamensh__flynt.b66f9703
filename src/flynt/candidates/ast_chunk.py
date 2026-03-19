"""Uses Python 3.9 AST to define a chunk of code as an AST node."""

import ast


"""Uses Python 3.9 AST to define a chunk of code as an AST node."""

import ast


class AstChunk:

    def __init__(self, node: ast.AST) -> None:
        """Initialize the AstChunk with an AST node."""
        self._node = node

    @property
    def start_line(self) -> int:
        """Return the starting line number of the AST node."""
        return self._node.lineno

    @property
    def start_idx(self) -> int:
        """Return the starting column index of the AST node."""
        return self._node.col_offset

    @property
    def end_idx(self) -> int:
        """Return the ending column index of the AST node."""
        return self._node.end_col_offset

    @property
    def end_line(self) -> int:
        """Return the ending line number of the AST node."""
        return self._node.end_lineno

    @property
    def n_lines(self) -> int:
        """Return the number of lines the AST node spans."""
        return self.end_line - self.start_line + 1

    @property
    def quote_type(self) -> str:
        """Return the quote type used for string literals (' or \").
        
        Returns empty string for non-string nodes.
        """
        if isinstance(self._node, ast.Constant) and isinstance(self._node.value, str):
            # Try to determine quote type from the node's prefix attribute (Python 3.8+)
            if hasattr(self._node, 'prefix') and self._node.prefix:
                # Check for quote character in the prefix
                if '"' in self._node.prefix:
                    return '"'
                elif "'" in self._node.prefix:
                    return "'"
            # Default to double quote if we can't determine
            return '"'
        return ''

    def __str__(self) -> str:
        """Return a string representation of the chunk."""
        return f"AstChunk(line {self.start_line}:{self.start_idx}-{self.end_line}:{self.end_idx})"

    def __repr__(self) -> str:
        """Return a detailed string representation of the chunk."""
        return f"AstChunk(node={ast.dump(self._node)}, start=({self.start_line}, {self.start_idx}), end=({self.end_line}, {self.end_idx}))"

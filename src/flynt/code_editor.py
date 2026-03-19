import logging
import re
import string
import sys
from functools import lru_cache
from typing import Callable, List, Optional, Tuple

from flynt.candidates.ast_call_candidates import call_candidates
from flynt.candidates.ast_chunk import AstChunk
from flynt.candidates.ast_percent_candidates import percent_candidates
from flynt.exceptions import FlyntException
from flynt.state import State
from flynt.static_join.candidates import join_candidates
from flynt.static_join.transformer import transform_join
from flynt.string_concat.candidates import concat_candidates
from flynt.string_concat.transformer import transform_concat
from flynt.transform.transform import transform_chunk
from flynt.utils.format import QuoteTypes as qt
from flynt.utils.format import get_quote_type, get_string_prefix
from flynt.utils.utils import (
    apply_unicode_escape_map,
    contains_comment,
    unicode_escape_map,
)

noqa_regex = re.compile("#[ ]*noqa.*flynt")
flynt_skip_regex = re.compile(r"#\s*flynt:\s*skip")

log = logging.getLogger(__name__)


class CodeEditor:
    """CodeEditor applies local edits, and keeps most of the original code.

    As parsing and unparsing a file risks unintended changes ( escaped chars,
    formatting quirks, etc.), we try to keep most characters of the original,
    and only inject our edits on relevant locations.

    This class uses variable functions to identify candidate edit locations,
    tries to apply edits on candidates. The candidates factory must return candidates in
    the same order as they occur in the code (first line to last line, left to right chars).
    Given this property, whenever we decide to transform each candidate or not, we can
    add all code to the left of candidate to the result as there will be no edits there;
    and then append the optionally transformed candidate expression. After processing last
    candidate, we can add the rest of the file.
    """

    def __init__(self, code: str, len_limit: Optional[int],
        candidates_iter_factory: Callable, transform_func: Callable, state:
        State) ->None:
        """TODO: Implement this function"""
        self.code = code
        self.len_limit = len_limit
        self.candidates_iter_factory = candidates_iter_factory
        self.transform_func = transform_func
        self.state = state
        
        # Split code into lines, preserving line endings
        self.lines = code.splitlines(keepends=True)
        # Handle the case where the last line doesn't have a newline
        if self.lines and not self.lines[-1].endswith('\n'):
            self.lines[-1] += '\n'
        
        self.result = []  # Result accumulator
        self.current_line = 0  # Current line being processed
        self.current_idx = 0  # Current character index within current line
        self.edits = 0  # Count of successful edits

    def _byte_to_char_idx(self, line_no: int, byte_idx: int) ->int:
        """TODO: Implement this function"""
        # In Python 3, strings are Unicode and indices are character indices.
        # For the purposes of this code, byte_idx and char_idx are equivalent.
        return byte_idx

    def edit(self) ->Tuple[str, int]:
        """Apply edits to the original code."""
        candidates = self.candidates_iter_factory(self.code, self.state)
        
        for chunk in candidates:
            self.fill_up_to(chunk)
            self.try_chunk(chunk)
        
        self.add_rest()
        
        return ''.join(self.result), self.edits

    def code_between(self, start_line: int, start_idx: int, end_line: int,
        end_idx: int) ->str:
        """get source code in the original between two locations."""
        if start_line > end_line:
            return ""
        
        if start_line == end_line:
            return self.lines[start_line][start_idx:end_idx]
        
        # First line: from start_idx to end of line
        result = self.lines[start_line][start_idx:]
        
        # Middle lines (if any)
        for line_no in range(start_line + 1, end_line):
            result += self.lines[line_no]
        
        # Last line: from beginning to end_idx
        result += self.lines[end_line][:end_idx]
        
        return result

    @lru_cache(None)
    def code_in_chunk(self, chunk: AstChunk):
        """TODO: Implement this function"""
        return self.code_between(
            chunk.start_line,
            chunk.start_idx,
            chunk.end_line,
            chunk.end_idx
        )

    def fill_up_to(self, chunk: AstChunk) ->None:
        """TODO: Implement this function"""
        # If we're already past this chunk's line, nothing to add
        if self.current_line > chunk.start_line:
            return
        
        # Add complete lines before the chunk's line
        while self.current_line < chunk.start_line:
            self.result.append(self.lines[self.current_line])
            self.current_line += 1
            self.current_idx = 0
        
        # Add portion of current line up to chunk's start index
        if self.current_idx < chunk.start_idx:
            self.result.append(self.lines[self.current_line][self.current_idx:chunk.start_idx])
            self.current_idx = chunk.start_idx

    def fill_up_to_line(self, line: int) ->None:
        """TODO: Implement this function"""
        while self.current_line < line:
            self.result.append(self.lines[self.current_line])
            self.current_line += 1
            self.current_idx = 0

    def try_chunk(self, chunk: AstChunk) ->None:
        """Try applying a transform to a chunk of code.

        Transformation function is free to decide to refuse conversion,
        e.g. in edge cases that are not supported."""
        # Get the original code in this chunk
        original = self.code_in_chunk(chunk)
        
        # Try to transform
        result = self.transform_func(
            original,
            self.len_limit,
            self.state
        )
        
        if result is not None:
            converted, rest = result
            contract_lines = chunk.end_line - chunk.start_line + 1
            # Count newlines in converted to see if we expanded
            new_lines = converted.count('\n')
            is_raw = False
            self.maybe_replace(chunk, contract_lines, converted, rest, is_raw)

    def maybe_replace(self, chunk: AstChunk, contract_lines: int, converted:
        str, rest: str, is_raw: bool) ->None:
        """Given a possible edit, see if we want to apply it.

        For example, we might not want to change multiple lines."""
        # If conversion returned empty, skip
        if not converted:
            return
        
        # Check length limit
        if self.len_limit is not None:
            if len(converted) > self.len_limit:
                return
        
        # Check if we're not expanding lines when state says not to
        new_lines = converted.count('\n')
        if new_lines > contract_lines and not self.state.transform_concat_or_join:
            return
        
        # Apply the replacement
        # Add code from current position to chunk start
        self.result.append(self.lines[self.current_line][self.current_idx:chunk.start_idx])
        
        # Add the converted code
        self.result.append(converted)
        
        # Update position to after the chunk
        self.current_line = chunk.end_line
        self.current_idx = chunk.end_idx
        
        self.edits += 1

    def add_rest(self) ->None:
        """TODO: Implement this function"""
        # Add remaining lines from current position
        while self.current_line < len(self.lines):
            self.result.append(self.lines[self.current_line][self.current_idx:])
            self.current_line += 1
            self.current_idx = 0


def fstring_candidates(code, state):
    chunks = percent_candidates(code, state) + call_candidates(code, state)
    chunks.sort(key=lambda c: (c.start_line, c.start_idx))
    return chunks


def fstringify_code_by_line(code: str, state: State) -> Tuple[str, int]:
    """returns fstringified version of the code and amount of lines edited."""

    return _transform_code(
        code,
        fstring_candidates,
        transform_chunk,
        state,
    )


def fstringify_concats(code: str, state: State) -> Tuple[str, int]:
    """replace string literal concatenations with f-string expressions."""
    return _transform_code(
        code,
        concat_candidates,
        transform_concat,
        state,
    )


def fstringify_static_joins(code: str, state: State) -> Tuple[str, int]:
    """replace joins on static content with f-string expressions."""
    return _transform_code(
        code,
        join_candidates,
        transform_join,
        state,
    )


def _transform_code(
    code: str,
    candidates_iter_factory: Callable,
    transform_func: Callable,
    state: State,
) -> Tuple[str, int]:
    """returns fstringified version of the code and amount of lines edited."""
    return CodeEditor(
        code,
        state.len_limit,
        candidates_iter_factory,
        transform_func,
        state,
    ).edit()

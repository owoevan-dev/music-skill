"""What a key of the render cache holds of a code file: the code as Python parses it, and not the file's bytes.

A part's take is kept while the code that makes it is the same.  By the file's bytes, a comment or a line laid out
another way made every part be synthesized again, and a take that varies (a Surge XT part's) came back as another one.
By the parsed code only a change of the code does that, and none can be forgotten, as a version number kept by hand can.

A code file's identity is asked of `code_digest` alone; what is data (a bank, a preset file, a program, the code of a
user's plugin pack) keeps the hash of its bytes (played.file_hash).  Standard library only: surge.py, a module of the
synthesis closure, imports it."""

import ast
import hashlib
import json
from pathlib import Path

# by path, for the life of the process: a process runs the code it loaded, whatever stands on the disk since
_known = {}


def _without_docstrings(tree):
    """The tree with its docstrings taken out: a string as the first statement of a module, a class or a function, which
    no module here reads as data."""
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) and node.body:
            first = node.body[0]
            if (
                isinstance(first, ast.Expr)
                and isinstance(first.value, ast.Constant)
                and isinstance(first.value.value, str)
            ):
                node.body = node.body[1:] or ([] if isinstance(node, ast.Module) else [ast.Pass()])
    return tree


def _shape(node):
    """A tree as lists and strings: each node's type and each of its fields that holds something.  Written here and not
    by ast.dump, whose text differs from one Python to the next.  A field that is None or an empty list is left out, so
    one that a newer Python adds for syntax the file does not use changes nothing.  Constants go by ascii(): repr() asks
    the running Python's Unicode tables which characters can be printed, and those differ by version."""
    if isinstance(node, ast.AST):
        fields = ((name, getattr(node, name, None)) for name in node._fields if name != 'type_comment')
        return [type(node).__name__, *([name, _shape(v)] for name, v in fields if v is not None and v != [])]
    if isinstance(node, list):
        return [_shape(x) for x in node]
    return ascii(node)


def digest_of(data):
    """The digest of a Python file's code, from its bytes as they are: the parser reads a byte order mark, a coding line
    and CRLF as Python does when it runs the file.  Comments, blank lines, layout, line endings and docstrings do not
    move it.  Bytes that are no Python give `bytes:` and their own hash."""
    try:
        text = json.dumps(_shape(_without_docstrings(ast.parse(data))), separators=(',', ':'))
    except (SyntaxError, ValueError, RecursionError, MemoryError):
        return 'bytes:' + hashlib.sha256(data).hexdigest()
    return hashlib.sha256(text.encode()).hexdigest()


def code_digest(path):
    """`digest_of` the file at `path`, read once in a process."""
    path = Path(path).resolve()
    if path not in _known:
        _known[path] = digest_of(path.read_bytes())
    return _known[path]

"""Checked expression edits. Keep public signatures and all untouched source bytes."""
import os
import re
from core import Error, IDENT, parse

TARGET = re.compile(rf"[ \t]*({IDENT})[ \t]+")
EOL = re.compile(r"(\r\n?|\n)")


def signatures(text, funcs, only=None):
    """Emit the existing header through the operator, including the implicit stream marker."""
    if only is not None:
        funcs = [f for f in funcs if f.name==only]
        if not funcs:
            raise Error("E_EDIT",f"Unknown target {only}.")
    # parse() has rejected every separator except CR, LF and CRLF.
    # Unlike a patch, a signature needs no copy of the line endings.
    lines = text.splitlines()
    return "".join(lines[f.line-1].partition("=")[0].lstrip(" \t")+"=\n" for f in funcs)


def apply(text, funcs, patch, only=None):
    """Validate all replacements before returning either source or typed operations."""
    lines = EOL.split(text)
    by_name = {f.name:f for f in funcs}
    changes = {}
    for number,line in enumerate(EOL.split(patch)[::2],1):
        bad = re.search(r"[^\t -~]",line)
        if bad:
            raise Error("E_INPUT","Use ASCII and ordinary line endings.",number,bad.start()+1)
        if not line.strip():
            continue
        if only is None:
            match = TARGET.match(line)
            if not match:
                raise Error("E_EDIT","Expected NAME EXPR.",number)
            name,start = match[1],match.end()
        else:
            name,start = only,0
        if name not in by_name:
            raise Error("E_EDIT",f"Unknown target {name}.",number)
        fn = by_name[name]
        if fn.line in changes:
            raise Error("E_EDIT",f"Duplicate target {name}.",number)
        pos = 2*(fn.line-1)
        prefix = lines[pos].partition("=")[0]+"="
        lines[pos] = prefix+line[start:]
        changes[fn.line] = number,start-len(prefix)
    if not changes:
        raise Error("E_EDIT","Empty edit.")
    result = "".join(lines)
    try:
        updated = parse(result)
    except Error as exc:
        # Translate locations from the reconstructed module back to the edit.
        if exc.line in changes:
            exc.line,delta = changes[exc.line]
            exc.column = max(1,exc.column+delta)
        raise
    return result,updated


def write(path, text):
    """Replace a separate output only after the whole new file has been written."""
    import tempfile
    temp = None
    try:
        with tempfile.NamedTemporaryFile(dir=os.path.realpath(os.path.dirname(path) or "."),
                                         delete=False) as file:
            temp = file.name
            file.write(text.encode("utf-8"))
        os.replace(temp,path)
        temp = None
    finally:
        if temp is not None:
            os.unlink(temp)

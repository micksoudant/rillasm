"""Checked function edits on trusted, local UTF-8 sources. No target execution."""
import ast
import fcntl
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import tempfile

from language import Error, parse, syntax


def reject(reason):
    raise Error(None, "E_EDIT", reason)


def token(path, name, data, program):
    # Fixed-width decimal is cheap to copy with both trial tokenizers.
    # This guards stale edits. It is not an authorization credential.
    key = hashlib.sha256(os.fsencode(path.resolve()) + b"\0" + name.encode() + b"\0" + data)
    key.update(json.dumps(program.sources[2:], separators=(",", ":")).encode())
    return f"{int.from_bytes(key.digest(), 'big') % 10**18:018d}"


def start_line(fn, text):
    if not fn.decorator_list:
        return fn.lineno
    # Decorator AST positions can point inside a parenthesized multi-line form.
    import io
    import tokenize
    first = fn.decorator_list[0].lineno
    return max(t.start[0] for t in tokenize.generate_tokens(io.StringIO(text).readline)
               if t.string == "@" and t.start[0] <= first)


def changes(body, payload):
    """Use a whole indented body or a list of sequential, unique substring replacements."""
    if not payload.lstrip().startswith("["):
        if not payload.strip():
            reject("Empty function body.")
        return payload.removesuffix("\n")
    try:
        pairs = json.loads(payload)
    except ValueError:
        reject("Expected JSON [[old,new],...].")
    if not isinstance(pairs, list) or not pairs:
        reject("Expected at least one replacement.")
    for pair in pairs:
        if (not isinstance(pair, list) or len(pair) != 2 or
                not all(isinstance(s, str) and "\r" not in s and "\0" not in s for s in pair)):
            reject("Each replacement needs two strings with LF line endings.")
        old, new = pair
        if not old or body.find(old) < 0 or body.find(old) != body.rfind(old):
            reject("Expected one unambiguous match in this function body.")
        body = body.replace(old, new, 1)
    return body


def locate(text, path, name):
    tree = syntax(text, path)
    matches = [f for f in tree.body if isinstance(f, ast.FunctionDef) and f.name == name]
    if len(matches) != 1:
        reject(f"Expected one local function {name!r}.")
    fn = matches[0]
    # Compare every other declaration and the complete function header after editing.
    first = fn.body[0]
    fn.body = []
    return fn, first, ast.dump(tree)


def interface(fn):
    return tuple(fn.args.items()), fn.ret, fn.kernel, fn.export


def revise(path, name, data, revision, payload):
    text = data.decode("utf-8")
    if "\r" in text.replace("\r\n", "") or ("\r\n" in text and "\n" in text.replace("\r\n", "")):
        reject("Use consistent LF or CRLF line endings.")
    newline = "\r\n" if "\r\n" in text else "\n"
    text = text.replace("\r\n", "\n")
    fn, first, outer = locate(text, path, name)
    old = parse(text, str(path), interface=True)
    current = token(path, name, data, old)
    lines = text.split("\n")
    if not revision:
        top = start_line(fn, text)
        return current + "\n" + "\n".join(lines[top-1:fn.end_lineno]) + "\n"
    if current != revision:
        reject("Stale revision. Inspect the function again.")
    # Python AST column offsets count UTF-8 bytes. Slice bytes before decoding.
    row = first.lineno - 1
    lead = lines[row].encode()[:first.col_offset].decode()
    inline = bool(lead.strip())
    prefix = "".join(line + "\n" for line in lines[:row]) + (lead if inline else "")
    tail = lines[fn.end_lineno-1].encode()[fn.end_col_offset:].decode()
    suffix = "\n".join([tail, *lines[fn.end_lineno:]])
    body = text[len(prefix):len(text)-len(suffix)]
    updated = changes(body, payload.replace("\r\n", "\n"))
    if "\r" in updated or "\0" in updated:
        reject("Invalid control character in replacement.")
    if inline and not payload.lstrip().startswith("["):
        prefix = prefix.rstrip(" \t")
        updated = "\n" + updated
    candidate = prefix + updated + suffix
    if locate(candidate, path, name)[2] != outer:
        reject("Only the selected body may change.")
    new = parse(candidate, str(path))
    if interface(old[name]) != interface(new[name]):
        reject("Replacement changes the inferred signature or kernel mode.")
    if old.sources[2:] != new.sources[2:]:
        reject("Imported source changed during edit.")
    result = candidate.replace("\n", newline).encode("utf-8")
    return result, token(path, name, result, new)


def check_labels(source, replacement):
    label = "security.selinux"
    def read(fd):
        return os.getxattr(fd, label) if label in os.listxattr(fd) else None
    if read(source) != read(replacement):
        reject("Cannot preserve the source SELinux label.")


def edit(path, name, revision):
    path = Path(path)
    if path.suffix != ".rill" or not stat.S_ISREG(path.lstat().st_mode):
        reject("Select a regular .rill file.")
    # Take input before acquiring a lock. A stale revision must fail even after a wait.
    payload = sys.stdin.buffer.read().decode("utf-8") if revision else None
    with path.open("rb") as source:
        if revision:
            fcntl.flock(source, fcntl.LOCK_EX)
        original = os.fstat(source.fileno())
        data = source.read()
        if not revision:
            return revise(path, name, data, None, None)
        if original.st_nlink == 0:
            reject("Stale revision. Inspect the function again.")
        if original.st_nlink != 1 or original.st_uid != os.geteuid() or not original.st_mode & stat.S_IWUSR:
            reject("Edit requires a writable, singly linked source owned by the caller.")
        if original.st_mode & (stat.S_ISUID | stat.S_ISGID | stat.S_ISVTX):
            reject("Special mode bits require a metadata-aware editor.")
        if any(x != "security.selinux" for x in os.listxattr(source.fileno())):
            reject("Extended file attributes require a metadata-aware editor.")
        result, next_revision = revise(path, name, data, revision, payload)
        # Never truncate the original. Serialize cooperating edits and check the path again
        # immediately before publication. External writers must coordinate separately.
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as out:
            tmp = Path(out.name)
            try:
                out.write(result)
                out.flush()
                if os.fstat(out.fileno()).st_gid != original.st_gid:
                    os.fchown(out.fileno(), -1, original.st_gid)
                if "system.posix_acl_access" in os.listxattr(out.fileno()):
                    reject("Cannot preserve permissions under a default ACL.")
                os.fchmod(out.fileno(), original.st_mode & 0o777)
                check_labels(source.fileno(), out.fileno())
                os.fsync(out.fileno())
                now = path.lstat()
                if not os.path.samestat(original, now) or now.st_ctime_ns != original.st_ctime_ns:
                    reject("Source changed during edit.")
                os.replace(tmp, path)
            finally:
                tmp.unlink(missing_ok=True)
    return "ok " + next_revision + "\n"

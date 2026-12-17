"""Static project graph. Import sibling Rill source only, with per-file namespaces."""
import ast as A
from pathlib import Path
import re
from language import Error, Lower, kernel_body, name, signatures, syntax


class Program(dict):
    def __init__(self):
        super().__init__()
        self.files = []
        self.project = False


def resolve(source, path):
    program = Program()
    complete, visiting = {}, set()
    root = Path(path).resolve() if path and str(path)!="-" else None

    def unit(text, file, module):
        if file:
            visiting.add(file)
            program.files.append(str(file))
        mod = syntax(text, file if module else path)
        scope, nodes, exports = {}, [], set()
        for node in mod.body:
            if isinstance(node, A.ImportFrom):
                program.project = True
                if (nodes or not root or node.level or
                        not re.fullmatch(r"[a-zA-Z_]\w*",node.module or "",re.ASCII)):
                    raise Error(node,"E_IMPORT","Import sibling names first in a .rill file.")
                dep = root.with_name(node.module+".rill")
                if dep.is_symlink() or not dep.is_file():
                    raise Error(node,"E_IMPORT",f"Expected regular sibling file {dep.name}.")
                if dep in visiting:
                    raise Error(node,"E_CYCLE",f"Import cycle through {dep.name}.")
                if dep not in complete:
                    try:
                        child = dep.read_text(encoding="utf-8")
                    except (OSError, UnicodeError) as e:
                        raise Error(node,"E_IMPORT",str(e)) from None
                    complete[dep] = unit(child,dep,node.module)
                for alias in node.names:
                    key = alias.name
                    if alias.asname or key not in complete[dep]:
                        raise Error(alias,"E_EXPORT",f"Expected an explicit @export from {node.module}.")
                    if key in scope:
                        raise Error(alias,"E_DUP",f"Duplicate import {key}.")
                    scope[key] = complete[dep][key]
            else:
                if isinstance(node,A.FunctionDef):
                    if module and node.name=="main":
                        raise Error(node,"E_MAIN","An imported module cannot define main.")
                    if node.decorator_list and name(node.decorator_list[0])=="export":
                        program.project = True
                        node.decorator_list.pop(0)
                        exports.add(node.name)
                if isinstance(node,A.Assign) and any(name(t) in scope for t in node.targets):
                    raise Error(node,"E_DUP","Constant conflicts with imported function.")
                nodes.append(node)
        local = signatures(nodes)
        for key,fn in local.items():
            if key in scope:
                raise Error(fn.node,"E_DUP",f"Import conflicts with {key}.")
            fn.module = module
            scope[key] = fn
            program[f"{module}.{key}" if module else key] = fn
        for fn in local.values():
            fn.body = kernel_body(fn) if fn.kernel else Lower(fn, scope).run()
        if file:
            visiting.remove(file)
        return {key:local[key] for key in exports}

    unit(source,root,"")
    if not program:
        raise Error(None, "E_EMPTY", "Define at least one function.")
    return program

"""Static project graph. Import sibling Rill source only, with per-file namespaces."""
import ast as A
from pathlib import Path
import re
from layouts import Layout, layout
from language import Error, Lower, kernel_body, name, signatures, syntax


class Program(dict):
    def __init__(self):
        super().__init__()
        self.files = []
        self.sources = []
        self.layouts = {}
        self.project = False


def resolve(source, path, interface=False):
    program = Program()
    complete, visiting = {}, set()
    root = Path(path).resolve() if path and str(path)!="-" else None

    def unit(text, file, module):
        if file:
            visiting.add(file)
            program.files.append(str(file))
        program.sources.extend((module,text))
        mod = syntax(text, file if module else path)
        scope, nodes, exports, layouts = {}, [], set(), {}
        declarations=False
        for node in mod.body:
            if isinstance(node, A.ImportFrom):
                program.project = True
                if (declarations or not root or node.level or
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
                    if key in scope or key in layouts:
                        raise Error(alias,"E_DUP",f"Duplicate import {key}.")
                    item = complete[dep][key]
                    (layouts if isinstance(item,Layout) else scope)[key] = item
            else:
                declarations=True
                if isinstance(node,(A.FunctionDef,A.ClassDef)):
                    if module and node.name=="main":
                        raise Error(node,"E_MAIN","An imported module cannot define main.")
                    if node.decorator_list and name(node.decorator_list[0])=="export":
                        program.project = True
                        node.decorator_list.pop(0)
                        exports.add(node.name)
                if isinstance(node,A.ClassDef):
                    program.project = True
                    key = node.name
                    if key in scope or key in layouts:
                        raise Error(node,"E_DUP",f"Conflicting record name {key}.")
                    layouts[key] = layout(node,module,key in exports)
                    program.layouts[layouts[key].tag] = layouts[key]
                    continue
                if isinstance(node,A.Assign) and any(name(t) in scope or name(t) in layouts for t in node.targets):
                    raise Error(node,"E_DUP","Constant conflicts with imported function.")
                nodes.append(node)
        local = signatures(nodes,layouts)
        for key,fn in local.items():
            if key in scope or key in layouts:
                raise Error(fn.node,"E_DUP",f"Import conflicts with {key}.")
            fn.module = module
            fn.export = key in exports
            scope[key] = fn
            program[f"{module}.{key}" if module else key] = fn
        for fn in (() if interface else local.values()):
            fn.body = kernel_body(fn) if fn.kernel else Lower(fn, scope, layouts).run()
        if file:
            visiting.remove(file)
        return {key:layouts[key] if key in layouts else local[key] for key in exports}

    unit(source,root,"")
    if not program and not program.layouts:
        raise Error(None, "E_EMPTY", "Define at least one function.")
    return program

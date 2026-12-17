"""Experimental single-file static record methods. Expansion only, never execute Python source."""
import ast
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"skills/rillasm/scripts"))
from language import Error,RESERVED,parse,syntax
from primitives import RESULT


def expand(source):
    tree=syntax(source)
    # This experiment has a single, explicit method namespace. No implicit dispatch.
    occupied={d.name for d in tree.body if isinstance(d,(ast.FunctionDef,ast.ClassDef))}
    occupied.update(f.target.id for c in tree.body if isinstance(c,ast.ClassDef)
                    for f in c.body if isinstance(f,ast.AnnAssign) and isinstance(f.target,ast.Name))
    occupied.update(RESERVED)
    occupied.update(RESULT)
    occupied.update(("main","span","Span"))
    methods={}
    body=[]
    for node in tree.body:
        if not isinstance(node,(ast.ClassDef,ast.FunctionDef)):
            raise ValueError("Only local classes and functions are supported.")
        body.append(node)
        if isinstance(node,ast.FunctionDef):
            if node.decorator_list:
                raise ValueError("No function decorators in this experiment.")
            continue
        if node.decorator_list or node.bases or node.keywords or getattr(node,"type_params",None):
            raise ValueError("Use a plain class with scalar fields first.")
        fields=[]
        for item in node.body:
            if isinstance(item,ast.AnnAssign) and body[-1] is node:
                fields.append(item)
                continue
            if not isinstance(item,ast.FunctionDef) or not fields:
                raise ValueError("Declare scalar fields before methods.")
            args=item.args.args
            if (item.decorator_list or not args or args[0].annotation or item.args.posonlyargs or
                item.args.vararg or item.args.kwarg or item.args.kwonlyargs or item.args.defaults or
                getattr(item,"type_params",None) or item.name in occupied or item.name in methods):
                raise ValueError("Use a unique method and an untyped first parameter.")
            methods[item.name]=(node.name,args[1:])
            args[0].annotation=ast.Subscript(ast.Name("Span",ast.Load()),ast.Name(node.name,ast.Load()),ast.Load())
            body.append(item)
        node.body=fields
        node.decorator_list=[ast.Name("record",ast.Load())]
    tree.body=body

    class Calls(ast.NodeTransformer):
        def visit_Call(self,call):
            self.generic_visit(call)
            if isinstance(call.func,ast.Attribute):
                receiver=call.func.value
                if not isinstance(receiver,ast.Name) or call.func.attr not in methods:
                    raise ValueError("Call a declared method on a named record span.")
                owner,params=methods[call.func.attr]
                if call.keywords or any(isinstance(a,ast.Starred) for a in call.args):
                    raise Error(call,"E_ARITY","Use explicit positional method arguments.")
                if len(call.args)!=len(params):
                    args=",".join(p.arg+":"+(ast.unparse(p.annotation) if p.annotation else "u64")
                                  for p in params)
                    raise Error(call,"E_ARITY",f"{owner}.{call.func.attr}({args}) got {len(call.args)}")
                call.args.insert(0,receiver)
                call.func=ast.Name(call.func.attr,ast.Load())
            elif isinstance(call.func,ast.Name) and call.func.id in methods:
                raise ValueError("Use a named receiver for method calls.")
            return call

    tree=ast.fix_missing_locations(Calls().visit(tree))
    code=ast.unparse(tree)+"\n"
    if ast.dump(syntax(code))!=ast.dump(tree):
        raise ValueError("Expansion did not round-trip.")
    return code


def checked(source):
    code=expand(source)
    parse(code)
    return code


if __name__=="__main__":
    try:
        sys.stdout.write(checked(sys.stdin.buffer.read().decode("utf-8")))
    except Error as e:
        sys.exit(f"{e.info['line']}:{e.info['column']} {e.info['code']} {e}")
    except (ValueError,SyntaxError,RecursionError) as e:
        sys.exit(str(e))

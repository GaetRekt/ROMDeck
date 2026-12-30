"""Check RPC names and positional arity without importing Decky or contacting Steam."""
import ast
from pathlib import Path
import re


def validate(rpc: str, backend: str):
    plugin = next(n for n in ast.parse(backend).body if isinstance(n, ast.ClassDef) and n.name == 'Plugin')
    methods = {n.name: n for n in plugin.body if isinstance(n, ast.AsyncFunctionDef) and not n.name.startswith('_')}
    calls = re.findall(r"callable<\[(.*?)\],[^\n]*?\('([a-z_]+)'\)", rpc)
    if not calls:
        raise ValueError('No frontend callables found')
    errors = []
    for args, name in calls:
        method = methods.get(name)
        if method is None:
            errors.append(f'Missing backend RPC: {name}')
            continue
        count = len(args.split(',')) if args.strip() else 0
        maximum = len(method.args.posonlyargs + method.args.args) - 1
        minimum = maximum - len(method.args.defaults)
        if not minimum <= count <= maximum:
            errors.append(f'{name}: frontend sends {count} args, backend accepts {minimum}..{maximum}')
    unused = methods.keys() - {name for _, name in calls}
    if unused:
        errors.append('Backend RPCs missing from frontend contract: ' + ', '.join(sorted(unused)))
    if errors:
        raise ValueError('\n'.join(errors))
    return len(calls), len(methods)


def main():
    root = Path(__file__).resolve().parents[1]
    frontend, backend = validate((root/'src/rpc.ts').read_text(), (root/'main.py').read_text())
    index = (root/'src/index.tsx').read_text()
    for needle in ('routerHook.addRoute', 'routerHook.removeRoute', "callNavigation('CloseSideMenus')"):
        if needle not in index:
            raise ValueError('Missing route lifecycle feature: ' + needle)
    print(f'RPC contract: {frontend} frontend methods / {backend} backend RPCs / names and arity match')


if __name__ == '__main__':
    main()

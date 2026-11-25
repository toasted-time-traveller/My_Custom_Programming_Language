import argparse, pathlib, sys
from .lexer import Lexer
from .parser import Parser
from .interpreter import Interpreter
from .errors import ToastedError

BANNER = r'''  _____ _____ _____ _____ _____ _____    _____ _____ _____ _____ _____ _____
 |_   _|  _  |  _  |  ___|_   _|_   _|  |_   _|   __| __  | __  |   | |   __|
   | | |     |   __|  _|   | |   | |      | | |   __|    -|    -| | | |__   |
   |_| |__|__|__|  |_____| |_|   |_|      |_| |_____|__|__|__|__|_|___|_____|
                         toasted-traveller v0.1.0
'''

def execute(source, vm=None):
    vm=vm or Interpreter()
    tree=Parser(Lexer(source).scan()).parse(); vm.run(tree)
    return vm

def repl():
    vm=Interpreter(); print(BANNER); print('Type :help for help, :quit to leave. Statements can span lines only inside braces.')
    while True:
        try: line=input('toast> ')
        except (EOFError,KeyboardInterrupt): print(); break
        if line.strip() in (':quit',':q'): break
        if line.strip()==':help': print(vm._help()); continue
        if not line.strip(): continue
        try: execute(line,vm)
        except ToastedError as e: print(f'  [toast] {e}')

def main():
    p=argparse.ArgumentParser(prog='toast',description='A tiny puzzle-and-pentest-flavoured toy language.')
    p.add_argument('file',nargs='?',help='A .toast source file; omit for the REPL')
    p.add_argument('--version',action='version',version='toasted-traveller 0.1.0')
    args=p.parse_args()
    if not args.file: repl(); return 0
    path=pathlib.Path(args.file)
    try: execute(path.read_text(encoding='utf-8'))
    except (OSError,ToastedError) as e: print(f'toast: {e}',file=sys.stderr); return 1
    return 0

if __name__=='__main__': raise SystemExit(main())

import argparse, pathlib, sys
from .lexer import Lexer
from .parser import Parser
from .interpreter import Interpreter
from .errors import ToastedError

VERSION='0.3.0'
BANNER=r'''  _____ _____ _____ _____ _____ _____    _____ _____ _____ _____ _____ _____
 |_   _|  _  |  _  |  ___|_   _|_   _|  |_   _|   __| __  | __  |   | |   __|
   | | |     |   __|  _|   | |   | |      | | |   __|    -|    -| | | |__   |
   |_| |__|__|__|  |_____| |_|   |_|      |_| |_____|__|__|__|__|_|___|_____|
                    toasted-traveller v'''+VERSION+r'''
                         A language for curious crumbs
'''

def execute(source,vm=None,filename='<source>'):
    vm=vm or Interpreter()
    try:
        tree=Parser(Lexer(source).scan()).parse();vm.run(tree)
    except ToastedError as e:
        raise type(e)(f'{filename}: {e}') from e
    return vm

def repl():
    vm=Interpreter();print(BANNER);print('Type :help for commands, :quit to leave. Blocks can span lines.')
    buffer=[];depth=0
    while True:
        try:line=input('.... ' if buffer else 'toast> ')
        except (EOFError,KeyboardInterrupt):print();break
        cmd=line.strip()
        if not buffer and cmd in (':quit',':q'):break
        if not buffer and cmd==':help':print('REPL: :help :quit :vars :trace :journal :achievements :reset');print('Language: '+vm.globals.get('help')());continue
        if not buffer and cmd==':vars':print({k:v for k,v in vm.globals.values.items() if not k.startswith('_') and k not in ('math','crypto','cube','pentest','logic','string','binary')});continue
        if not buffer and cmd==':trace':vm.trace=not vm.trace;print(f'Trace {"on" if vm.trace else "off"}.');continue
        if not buffer and cmd==':journal':print('\n'.join(vm.journal) or '(empty journal)');continue
        if not buffer and cmd==':achievements':print(', '.join(sorted(vm.achievements)) or '(none yet)');continue
        if not buffer and cmd==':reset':vm=Interpreter();print('Fresh session. Crumbs swept.');continue
        buffer.append(line);depth+=line.count('{')-line.count('}')
        if depth>0:continue
        source='\n'.join(buffer);buffer=[];depth=0
        try:execute(source,vm)
        except ToastedError as e:print(f'  [toast] {e}')

def main():
    p=argparse.ArgumentParser(prog='toast',description='Toasted Traveller — a security-first language for assessments, analysis, puzzles and labs.')
    p.add_argument('file',nargs='?',help='A .toast source file; omit for the REPL')
    p.add_argument('--version',action='version',version=f'toasted-traveller {VERSION}')
    p.add_argument('--trace',action='store_true',help='show interpreter execution trace')
    p.add_argument('--max-steps',type=int,default=100000,help='execution step limit (default: 100000)')
    args=p.parse_args()
    if args.max_steps<1:p.error('--max-steps must be positive')
    if not args.file:repl();return 0
    path=pathlib.Path(args.file)
    try:execute(path.read_text(encoding='utf-8'),Interpreter(max_steps=args.max_steps,trace=args.trace),str(path))
    except (OSError,ToastedError) as e:print(f'toast: {e}',file=sys.stderr);return 1
    return 0
if __name__=='__main__':raise SystemExit(main())

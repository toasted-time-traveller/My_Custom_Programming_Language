import argparse, pathlib, sys, json
from .lexer import Lexer
from .parser import Parser
from .interpreter import Interpreter
from .errors import ToastedError

VERSION='0.5.0'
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

def main(argv=None):
    argv=list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0]=='assessments':
        from .security_core.store import AssessmentStore
        from .security_core.reporting import render
        store=AssessmentStore(); sub=argv[1:]
        if not sub or sub[0]=='list':
            for item in store.list(): print(f"{item['id']}  {item['status']:12} {item['name']}")
            return 0
        if sub[0]=='show' and len(sub)>1:
            try: print(json.dumps(store.get(sub[1]),indent=2,ensure_ascii=False)); return 0
            except KeyError as exc: print(f"toast: {exc}",file=sys.stderr); return 1
        if sub[0]=='status' and len(sub)==3:
            try: store.set_status(sub[1],sub[2]); print(f"Assessment {sub[1]} status: {sub[2]}"); return 0
            except (KeyError,ValueError) as exc: print(f"toast: {exc}",file=sys.stderr); return 1
        if sub[0]=='finding-status' and len(sub)==4:
            try:
                store.set_finding_status(sub[1],sub[2],sub[3])
                print(f"Finding {sub[2]} status: {sub[3]}"); return 0
            except (KeyError,ValueError) as exc: print(f"toast: {exc}",file=sys.stderr); return 1
        if sub[0]=='export' and len(sub)>1:
            try: record=store.get(sub[1]); fmt=sub[2] if len(sub)>2 else 'json'; print(render(record,fmt)); return 0
            except (KeyError,ValueError) as exc: print(f"toast: {exc}",file=sys.stderr); return 1
        print('Usage: toast assessments [list|show ID|status ID STATUS|finding-status ID FINDING_ID STATUS|export ID [json|md|html|csv]]',file=sys.stderr); return 2
    if argv and argv[0]=='doctor':
        from .security_core.adapters import AdapterRegistry
        print('Toast external-tool diagnostics')
        for info in AdapterRegistry().inspect():
            state='available' if info.installed else 'not installed'
            print(f"{info.name:12} {state:14} {info.version or info.executable}")
            if info.capabilities: print('  capabilities: '+', '.join(info.capabilities))
        return 0
    p=argparse.ArgumentParser(prog='toast',description='Toasted Traveller — a security-first language for assessments, analysis, puzzles and labs.')
    p.add_argument('file',nargs='?',help='A .toast source file; omit for the REPL')
    p.add_argument('--version',action='version',version=f'toasted-traveller {VERSION}')
    p.add_argument('--trace',action='store_true',help='show interpreter execution trace')
    p.add_argument('--max-steps',type=int,default=100000,help='execution step limit (default: 100000)')
    args=p.parse_args(argv)
    if args.max_steps<1:p.error('--max-steps must be positive')
    if not args.file:repl();return 0
    path=pathlib.Path(args.file)
    try:execute(path.read_text(encoding='utf-8'),Interpreter(max_steps=args.max_steps,trace=args.trace),str(path))
    except (OSError,ToastedError) as e:print(f'toast: {e}',file=sys.stderr);return 1
    return 0
if __name__=='__main__':raise SystemExit(main())

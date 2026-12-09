# Toast Language Specification (0.4)

This document defines the implemented surface syntax and runtime behaviour.

## Source model

- UTF-8 source text; `.toast` file extension.
- `#` begins a line comment.
- Newlines and `;` separate statements; braces delimit blocks.
- Identifiers begin with a letter or `_`; subsequent characters may be letters, digits or `_`.
- Strings use single or double quotes and support `\\n`, `\\t`, `\\r`, `\\\\`, `\\"` and `\\'` escapes.
- Numeric literals are decimal integers or decimal fractions.

## Grammar sketch

```ebnf
program       = { statement, separators } ;
statement     = declaration | security_declaration | function | conditional | while_loop | for_loop
              | return_stmt | break_stmt | continue_stmt | block | expression ;
declaration   = ("let" | "toast"), identifier, "=", expression ;
security_declaration = target_decl | scope_decl | assessment_decl ;
target_decl   = "target", string, "{", property_list, "}" ;
scope_decl    = "scope", string, "{", property_list, "}" ;
assessment_decl = "assessment", string, "{", property_list, "}" ;
property_list = { identifier, ":", expression, separators } ;
function      = ("fn" | "bake"), identifier, "(", [parameters], ")", block ;
parameters    = identifier, { ",", identifier } ;
conditional   = "if", expression, block, ["else", (block | conditional)] ;
while_loop    = "while", expression, block ;
for_loop      = "for", identifier, "in", expression, block ;
return_stmt   = "return", [expression] ;
block         = "{", { statement, separators }, "}" ;
```

Expressions support list literals `[a, b]`, map literals `{"key": value}`, calls, indexing, standard-library member access, unary `-`/`not`, and binary operators.

## Operator precedence (high to low)

| Precedence | Operators |
|---:|---|
| 7 | unary `-`, `not` |
| 6 | `*`, `/`, `%` |
| 5 | `+`, `-` |
| 4 | `<`, `>`, `<=`, `>=` |
| 3 | `==`, `!=` |
| 2 | `and` |
| 1 | `or` |
| 0 | assignment `=` |

## Values and rules

Toast values are `number`, `string`, `boolean`, `null`, `list`, `map` and `function`. `+` combines two numbers, two strings or two lists. `-`, `*`, `/`, `%` require numbers. Equality compares values. Boolean `and` and `or` short-circuit and return booleans. Falsey values are `null`, `false`, numeric zero and the empty string; empty lists/maps are truthy. Blocks create child scopes; assignment updates the nearest existing binding. Functions use lexical closures. `for` iterates list items, string characters or map keys.

## Runtime constraints

The interpreter counts execution steps and stops at the configured limit. Built-ins validate selected input sizes. Toast has no general-purpose file, process, import, reflection or network APIs. The journal persistence function is explicit `save_journal()`. Security `assessment` declarations persist assessment plans in the SQLite database under `TOAST_HOME` or `~/.toast`; declarations do not perform network activity.

## Implementation boundary

The lexer, parser, AST and evaluator are implemented in Python, but Toast source is parsed and evaluated under Toast's own rules. No Toast source is passed to Python `eval()` or `exec()`. This tree-walking interpreter is a distinct interpreted language; a bytecode compiler/VM is an optional future backend.

## Standard-library modules (0.4)

In addition to the original `math`, `crypto`, `cube`, `logic`, `string`, `binary`, `pentest` and `puzzle` capabilities, the security-first release exposes `security`, `recon`, `web`, `password`, `exploit`, `privilege`, `forensics`, `network`, `stego` and `opsec`. These are explicit Toast module namespaces. External adapters are optional and may require separately installed tools; see `README.md` and `SECURITY_MODEL.md` for their exact boundaries.

## Native security declarations (0.4)

`target`, `scope` and `assessment` are statement-level language constructs. They are not ordinary function calls. Each declaration takes a quoted name and a property block. Property values are ordinary Toast expressions. A target requires `address`; a scope requires a non-empty `allow` list and may specify `deny`, `authorised` and `notes`. An assessment requires quoted `target` and `scope` names which resolve to declarations in the current environment. It creates a persistent assessment plan.

The `authorised` field must be a boolean. A false or omitted value is suitable for planning and offline analysis; live adapters must require an explicitly authorised scope and enforce its allow/deny policy again at execution time.

# Toast language specification (0.6)

## Source

- UTF-8 text in `.toast` files. `#` starts a comment. A first line starting `#!` is ignored.
- A statement ends at a new line, `;` or the end of its block. Two statements on one line need `;` between them, except after a `}` that closes a block statement.
- New lines do not matter inside `( )`, `[ ]` and map braces, after a binary operator, or before a line that starts with `|>`, `.` or `?.`.
- Names start with a letter or `_`. Keywords are lower case and case-sensitive:
  `let toast const if else while for in fn bake return true false null and or not break continue match try catch finally throw import yield is`
- `target scope assessment finding within record test burn burnt from as` have special meaning only where a statement expects them, and can otherwise be used as names.

## Literals

| Kind | Examples |
|---|---|
| Number | `42` `1_000` `0xff` `0b1010` `0o17` `3.14` `1e-3` |
| Text | `"a"` `'a'` `"""many lines"""` |
| Raw text | `r"\d+"` |
| Formatted text | `f"{name} {ratio:.2f} {{braces}}"` |
| List | `[1, 2, ...more]` |
| Map | `{port: 443, "content-type": "x", [computed]: 1, shorthand, ...defaults}` |
| Comprehension | `[x * 2 for x in xs if x > 1]` `{[k]: v for k, v in m}` |

Escapes: `\n \t \r \0 \e \\ \" \'`, `\x41`, `\u00e9`, `\u{1F35E}`. A bare name as a map key is text; use `[name]` for a variable's value. At the start of a statement, `{` opens a block unless a key and `:` follow.

## Operators, loosest first

| Level | Operators | Notes |
|---:|---|---|
| 0 | `=` `+=` `-=` `*=` `/=` `%=` `**=` `//=` `<<=` `>>=` | Right-associative; the result is the assigned value |
| 1 | `yes if test else no` | |
| 2 | `\|>` | Passes the left value as the first argument |
| 3 | `??` | The right side is used when the left is null |
| 4 | `or` | Short-circuits; gives a boolean |
| 5 | `and` | Short-circuits; gives a boolean |
| 6 | `not` | |
| 7 | `==` `!=` `<` `>` `<=` `>=` `in` `not in` `is` `is not` | Cannot be chained |
| 8–10 | `\|`, then `^`, then `&` | Whole numbers |
| 11 | `<<` `>>` | |
| 12 | `..` | List of whole numbers; includes both ends |
| 13 | `+` `-` | |
| 14 | `*` `/` `//` `%` | `*` also repeats text and lists |
| 15 | unary `-` `~` | |
| 16 | `**` | Right-associative |
| 17 | call, `[index]`, `[from:to]`, `.name`, `?.name` | |

`x?.name` is null when `x` is null, or is a map without that key.

## Values

`number`, `string`, `boolean`, `null`, `list`, `map`, `function`, `module`, `generator`, `sealed`, `record`, and the names of your own records.

- **Truth:** `null`, `false`, `0` and `""` are false. Everything else is true, including empty lists and maps.
- **Equality** compares contents. Values of different types are never equal, so `1 == true` is false. `1 == 1.0` is true.
- **Order** exists between two numbers, two strings or two lists.
- **`+`** joins two numbers, two strings or two lists. Nothing is converted for you.
- **Map keys** are strings or numbers. `m.key` reads a key and fails if it is missing; `m.get(key, fallback)` does not.
- **Methods** win over keys in calls: `m.keys()` is always the method, whatever the data contains.
- **`is`** tests a type or record name. A map also matches the name in its `kind` key, so `f is Finding` works.

## Statements

```toast
let name = 1
const FIXED = 2
let [a, b, ...rest] = [1, 2, 3, 4]
let {host, port: p} = {host: "x", port: 1}
[a, b] = [b, a]

if a > b { print("a") } else if a == b { print("same") } else { print("b") }
while a < 10 { a += 1 }
for item in rest { print(item) }
for key, value in {x: 1} { print(key, value) }
for i, item in enumerate(rest) { print(i, item) }
```

Blocks have their own names. Assignment changes the nearest existing variable; `let` creates one. Each turn of a loop has fresh variables. Assigning to a constant is refused before the program starts where that can be seen, and when it happens otherwise.

`break` and `continue` work on the nearest loop in the same function.

### Functions

```toast
fn area(width, height = width, ...notes) { return width * height }
area(3)
area(height: 2, width: 5)
let double = x => x * 2
let add = (x, y) => x + y
let shout = fn(text) { return text.upper() }
```

Defaults are evaluated at each call and may use earlier parameters. A function without `return` gives null. Functions named once at the top level of a file can be called from anywhere in it. Calls may nest 10,000 deep; nesting through a built-in such as `map` is limited to roughly a hundred or two.

A function containing `yield` returns a generator. `yield` is not allowed inside `within`.

### match

`match value { pattern [if guard] => result }`. Arms are tried in order, and it is an error if none fits.

| Pattern | Matches |
|---|---|
| `5` `"x"` `null` | That value |
| `1..1023` | Numbers from 1 to 1023 |
| `a \| b` | Either; may not bind names |
| `name` / `_` | Anything, with or without naming it |
| `name is type` | That type |
| `[p, q]` / `[p, ...rest]` | Lists of exactly two / at least one |
| `{key: p, other}` | Maps and records that have those keys |
| `Name {key: p}` | That record, or a map whose `kind` is `Name` |

A result is an expression or a block, whose last expression is its value. Put a map result in parentheses.

### Errors

`throw value` (or `burn value`) raises. `catch e` receives a map with `kind`, `message`, `line`, `column` and `value`. Throwing a map with a `message` keeps its other keys. `finally` always runs. Running out of steps or memory cannot be caught.

Kinds raised by Toast: `name type index key value math match limit scope permission sealed security io import network assert runtime`, and `user` for thrown values.

### record

`record Name { field, field = default, fn method() { ... } }`. Methods read their record through `self`. Fields can be changed but not added. Equality compares type and fields.

### import

`import "path.toast"`, `import "path.toast" as name`, `import { a, b } from "path.toast"`. Paths are relative to the importing file. A file runs once. Names starting with `_` stay private.

### test

`test "name" { ... }` runs only under `toast test`. Useful functions: `assert`, `assert_equal`, `assert_throws`.

## Security declarations

```toast
target "web" { address: "192.0.2.10" description: "Example" }
scope "lab" { allow: ["192.0.2.0/24"] authorised: false }
assessment "review" { target: "web" scope: "lab" notes: "Plan only" }
finding "Example" { severity: "info" evidence: target_web }
```

| Declaration | Properties |
|---|---|
| `target` | `address` (required), `description` |
| `scope` | `allow` and/or `domains` (required), `deny`, `authorised`, `expires`, `max_requests`, `rate`, `notes` |
| `assessment` | `target`, `scope` (both required, by name), `notes` |
| `finding` | `severity` or `cvss` (required), `category`, `description`, `evidence`, `remediation`, `confidence`, `status`, `assessment` |

Each creates the global names `kind_name` and `last_kind`. A target or scope whose name is a usable identifier is also available under that name, unless a built-in has it. An assessment is saved to SQLite in `TOAST_HOME` (default `~/.toast`).

`within scope X { }`, where X is a scope's name or record, enforces that scope for everything called while the block runs. See the [security model](SECURITY_MODEL.md).

## Limits

| | |
|---|---|
| Steps (calls and loop turns) | 5,000,000; change with `--max-steps`, 0 for none |
| Text or list built by one operation | 50,000,000 items |
| Whole numbers | about 4,000,000 bits; 20,000 digits when printed |
| `..` and `range` | 5,000,000 items |

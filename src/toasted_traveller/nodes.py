"""The Toast syntax tree. Every node starts with its source line and column."""
from dataclasses import dataclass


@dataclass(slots=True)
class Node:
    line: int
    column: int


def _node(name, fields):
    from dataclasses import make_dataclass
    return make_dataclass(name, [(f, object) for f in fields.split()], bases=(Node,), slots=True)


# Expressions
Literal = _node("Literal", "value")
FString = _node("FString", "parts")                 # str or (expression, format)
Name = _node("Name", "name")
ListLit = _node("ListLit", "items")
MapLit = _node("MapLit", "pairs")                   # (key, value); key None means spread
Spread = _node("Spread", "value")
ListComp = _node("ListComp", "item names iterable test")
MapComp = _node("MapComp", "key value names iterable test")
Unary = _node("Unary", "op value")
Binary = _node("Binary", "op left right")
Logic = _node("Logic", "op left right")             # and, or, ??
TypeTest = _node("TypeTest", "value type_name negate")
Ternary = _node("Ternary", "test yes no")
Call = _node("Call", "fn args kwargs")
MethodCall = _node("MethodCall", "obj name args kwargs safe")
Member = _node("Member", "obj name safe")
Index = _node("Index", "obj index")
Slice = _node("Slice", "obj start stop")
Lambda = _node("Lambda", "name params body is_block")
Assign = _node("Assign", "target op value")
Match = _node("Match", "subject arms")              # (pattern, guard, body)

# Statements
Block = _node("Block", "body")
Let = _node("Let", "target value const")
ExprStmt = _node("ExprStmt", "value")
If = _node("If", "test yes no")
While = _node("While", "test body")
For = _node("For", "names iterable body")
Fn = _node("Fn", "name params body")
Record = _node("Record", "name params methods")
Return = _node("Return", "value")
Yield = _node("Yield", "value")
Break = _node("Break", "")
Continue = _node("Continue", "")
Throw = _node("Throw", "value")
Try = _node("Try", "body name handler final")
Import = _node("Import", "path alias names")
Within = _node("Within", "scope body")
Declare = _node("Declare", "kind name properties")
Test = _node("Test", "name body")

# Binding patterns, shared by let, for, parameters and match
PName = _node("PName", "name type_name")            # name may be None for `_`
PLiteral = _node("PLiteral", "value")
PRange = _node("PRange", "low high")
PList = _node("PList", "items rest")                # rest: None, or a name ("" to ignore)
PMap = _node("PMap", "type_name pairs")
POr = _node("POr", "options")


@dataclass(slots=True)
class Param:
    name: str
    default: object = None
    rest: bool = False

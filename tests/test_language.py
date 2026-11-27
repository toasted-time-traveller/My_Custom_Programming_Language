from toasted_traveller.lexer import Lexer
from toasted_traveller.parser import Parser
from toasted_traveller.interpreter import Interpreter
from toasted_traveller.errors import RuntimeErrorTT

def run(src):
    out=[]; vm=Interpreter(output=out.append); vm.run(Parser(Lexer(src).scan()).parse()); return out,vm

def test_variables_functions_and_closures():
    out,_=run('''toast x = 4
fn add(a, b) { return a + b }
print(add(x, 3))''')
    assert out==['7']

def test_for_while_and_assignment():
    out,_=run('''toast n = 0
for x in [1, 2, 3] { n = n + x }
while n < 8 { n = n + 1 }
print(n)''')
    assert out==['8']

def test_maps_lists_and_index_assignment():
    out,_=run('''toast m = {"port": 443, "open": true}
m["port"] = 80
print(m["port"])
toast xs = [1, 2]
xs[0] = 9
print(xs[0])''')
    assert out==['80','9']

def test_toast_type_rules_are_not_python_coercion():
    try:run('print("2" + 2)')
    except RuntimeErrorTT as e:assert 'expects two numbers' in str(e)
    else:assert False

def test_boolean_short_circuit():
    out,_=run('print(false and (1 / 0))\nprint(true or (1 / 0))')
    assert out==['false','true']

def test_tnirp_is_backwards_and_unwrap_decodes():
    out,vm=run('tnirp("Hello")\nprint(unwrap("olleH"))')
    assert out==['olleH','Hello']
    assert 'backwards-baker' in vm.achievements

def test_crypto_namespace():
    out,_=run('''print(crypto.rot("Gur synt vf va gur sbhegu sbk.", 13))
print(crypto.base64_decode(crypto.base64_encode("toast")))
print(crypto.sha256("abc"))''')
    assert out[0]=='The flag is in the fourth fox.' and out[1]=='toast'
    assert out[2]=='ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad'

def test_math_and_logic():
    out,_=run('''print(math.is_prime(997))
print(math.gcd(84, 30))
print(math.fibonacci(6))
print(logic.truth_table(["A", "B"]))''')
    assert out[0]=='true' and out[1]=='6' and out[2]=='[0, 1, 1, 2, 3, 5]'
    assert len(out[3].split('},'))==4

def test_cube_engine_and_known_scramble_solution():
    out,_=run('''toast scramble = "R U R' U' F2"
print(cube.apply(scramble)["valid"])
print(cube.apply(scramble + " " + cube.inverse(scramble))["solved"])
print(cube.solve(scramble)["verified"])
print(cube.simplify("R R R R"))''')
    assert out==['true','true','true','']

def test_cube_rejects_bad_notation():
    try:run('cube.apply("Q")')
    except RuntimeErrorTT as e:assert 'Invalid face-turn' in str(e)
    else:assert False

def test_pentest_is_simulated_and_restricted():
    out,_=run('''print(pentest.scan("training-web")["mode"])
print(pentest.port("training-linux", 2049))''')
    assert out==['SIMULATION ONLY','open']
    try:run('pentest.scan("example.com")')
    except RuntimeErrorTT as e:assert 'Unknown sandbox' in str(e)
    else:assert False

def test_journal_and_secret():
    out,vm=run('''crumb("found the first crumb")
print(crumbs())
print(secret("42"))
print(achievements())''')
    assert 'found the first crumb' in out[0]
    assert 'answer is 42' in out[1]
    assert 'secret-finder' in out[2]

def test_execution_budget():
    vm=Interpreter(output=lambda x:None,max_steps=50)
    tree=Parser(Lexer('while true { }').scan()).parse()
    try:vm.run(tree)
    except RuntimeErrorTT as e:assert 'Execution limit' in str(e)
    else:assert False

def test_pentest_challenge_hints_and_scoring():
    out,_=run('''print(pentest.challenge("web-01")["title"])
print(pentest.hint("web-01", 1))
print(pentest.submit("web-01", "directory listing")["total_score"])
print(pentest.submit("web-01", "directory listing")["total_score"])
print(pentest.submit("logic-01", "42")["total_score"])
print(pentest.score())''')
    assert out[0]=='The Forgotten Directory'
    assert out[2:] == ['10','10','20','20']

def test_cube_all_face_turns_preserve_cubie_invariants():
    out,_=run('''for face in ["U", "R", "F", "D", "L", "B"] {
    print(cube.apply(face)["valid"])
}''')
    assert out==['true']*6

def test_labyrinth_oracle_and_nightmare_rewards():
    out,_=run('''print(pentest.labyrinth()[0])
print(pentest.oracle("web-01", 1))
print(pentest.nightmare())
print(pentest.submit("web-02", "information disclosure")["points_awarded"])
print(pentest.score())''')
    assert out[0]=='web-01'
    assert 'Nightmare mode enabled' in out[2]
    assert out[3:] == ['60','60']

def test_matrix_visualisation_and_forensics_module():
    out,_=run('''print(math.matrix_view([[1, 20], [300, 4]]))
print(forensics.sample_report()["mode"])''')
    assert '|   1  20 |' in out[0] and out[1]=='FICTIONAL'

def test_expensive_math_inputs_are_bounded():
    try:run('math.factorial(100000)')
    except RuntimeErrorTT as e:assert 'between 0 and 5000' in str(e)
    else:assert False

import unittest
from toasted_traveller.cli import execute
from toasted_traveller.interpreter import Interpreter
from toasted_traveller.lexer import Lexer
from toasted_traveller.parser import Parser
from toasted_traveller.errors import RuntimeErrorTT

class LanguageTests(unittest.TestCase):
    def run_code(self, source):
        output=[]; vm=Interpreter(output=output.append); execute(source,vm); return output,vm
    def test_hidden_print_and_decode(self):
        out,_=self.run_code('tnirp(decode("tnirp"))')
        self.assertEqual(out,['print'])
    def test_arithmetic_and_variables(self):
        out,_=self.run_code('let x = 6 * 7\ntnirp(x)')
        self.assertEqual(out,[42])
    def test_function_and_return(self):
        out,_=self.run_code('fn square(n) { return n * n }\ntnirp(square(9))')
        self.assertEqual(out,[81])
    def test_loop(self):
        out,_=self.run_code('let i = 0\nwhile i < 3 { tnirp(i)\ni = i + 1 }')
        self.assertEqual(out,[0,1,2])
    def test_simulated_lab(self):
        out,_=self.run_code('let r = scan_lab()\ntnirp(r["mode"])')
        self.assertEqual(out,['SIMULATION'])
    def test_if_else_and_boolean_logic(self):
        out,_=self.run_code('if true and not false { tnirp("yes") } else { tnirp("no") }')
        self.assertEqual(out,['yes'])
    def test_indexing_and_cipher_helpers(self):
        out,_=self.run_code('let xs = [10, 20, 30]\ntnirp(xs[1])\ntnirp(from_binary(to_binary(42)))\ntnirp(from_hex(to_hex("toast")))')
        self.assertEqual(out,[20,42,'toast'])
    def test_break_and_continue(self):
        out,_=self.run_code('let i = 0\nwhile i < 6 { i = i + 1\nif i == 2 { continue }\nif i == 5 { break }\ntnirp(i) }')
        self.assertEqual(out,[1,3,4])
    def test_step_limit(self):
        vm=Interpreter(max_steps=30)
        with self.assertRaises(RuntimeErrorTT): execute('while true { let x = 1 }',vm)

if __name__=='__main__': unittest.main()

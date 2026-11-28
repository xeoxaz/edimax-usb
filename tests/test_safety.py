"""Runtime guards must survive optimization without invoking hardware scripts."""
import ast
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
HEREDOC = re.compile(r"(?m)^[^\n]*<<'(?P<tag>PY\w*)'[^\n]*\n(?P<code>[\s\S]*?)^(?P=tag)[ \t]*$")


class SafetyTests(unittest.TestCase):
    def test_research_runtime_checks_cannot_be_optimized_away(self):
        for path in (ROOT / 'firmware-research').rglob('*'):
            if path.suffix not in ('.py', '.sh'):
                continue
            source = path.read_text(encoding='utf-8-sig')
            blocks = [source] if path.suffix == '.py' else [m['code'] for m in HEREDOC.finditer(source)]
            for block in blocks:
                with self.subTest(path=str(path.relative_to(ROOT))):
                    tree = ast.parse(block)
                    self.assertFalse(any(isinstance(node, ast.Assert) for node in ast.walk(tree)))
                    compile(tree, str(path), 'exec', optimize=2)

    def test_actual_workload_executes_and_checks_result_with_optimization(self):
        path = ROOT / 'firmware-research/unified-extension/workload.py'
        tree = ast.parse(path.read_text())
        function = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == 'execute')
        module = ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[]))

        class Program:
            def __init__(self):
                self.calls = []
                self.result = 9

            def upload(self, code, version):
                self.calls.append(('upload', code, version))

            def execute(self):
                self.calls.append(('execute',))
                return self.result

        for optimization in (0, 2):
            with self.subTest(optimization=optimization):
                program = Program()
                namespace = {'vm': program}
                exec(compile(module, str(path), 'exec', optimize=optimization), namespace)
                namespace['execute']([1, 2, 7], 9)
                self.assertEqual(program.calls, [('upload', b'\x01\x02\x07', 2), ('execute',)])
                program.result = 8
                with self.assertRaises(AssertionError):
                    namespace['execute']([1, 2, 7], 9)


if __name__ == '__main__':
    unittest.main()

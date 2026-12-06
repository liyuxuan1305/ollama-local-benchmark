import contextlib
import io
import unittest

from ollama_bench.cli import build_parser


class CliTests(unittest.TestCase):
    def test_invalid_numeric_options_fail_during_argument_parsing(self):
        parser = build_parser()
        for argv in (
            ["--timeout", "0", "list"],
            ["run", "--rounds", "0"],
            ["run", "--warmup", "-1"],
            ["run", "--num-predict", "nan"],
        ):
            with self.subTest(argv=argv), contextlib.redirect_stderr(io.StringIO()):
                with self.assertRaises(SystemExit) as raised:
                    parser.parse_args(argv)
            self.assertEqual(raised.exception.code, 2)


if __name__ == "__main__":
    unittest.main()

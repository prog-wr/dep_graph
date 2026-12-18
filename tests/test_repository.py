import io
import json
import sys
import unittest
from pathlib import Path
from unittest import mock
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from repository import (
    RepositoryError, get_dependencies, normalize, parse_requirement)

REQUIRES = [
    "charset_normalizer<4,>=2", "idna<4,>=2.5", "Urllib3 (<3,>=1.26)",
    'PySocks!=1.5.7,>=1.5.6; extra == "socks"',
    'colorama; sys_platform == "win32"', "tool[extra1] @ https://x.y/z",
]


def response(data):
    return io.BytesIO(json.dumps(data).encode("utf-8"))


class ParseTest(unittest.TestCase):

    def test_names(self):
        cases = {
            "idna<4,>=2.5": "idna", "Urllib3 (<3,>=1.26)": "urllib3",
            "charset_normalizer": "charset-normalizer",
            "tool[extra1] @ https://x.y/z": "tool",
            'colorama; sys_platform == "win32"': "colorama",
        }
        for line, name in cases.items():
            with self.subTest(line=line):
                self.assertEqual(parse_requirement(line), name)

    def test_extra_skipped(self):
        self.assertIsNone(parse_requirement('a>=1; extra == "socks"'))

    def test_bad_line(self):
        with self.assertRaises(RepositoryError):
            parse_requirement("<<<")

    def test_normalize(self):
        self.assertEqual(normalize("Foo_Bar.baz"), "foo-bar-baz")


class DependenciesTest(unittest.TestCase):

    @mock.patch("repository.urlopen")
    def test_dependencies(self, urlopen):
        urlopen.return_value = response({"info": {"requires_dist": REQUIRES}})
        names = get_dependencies("requests", "https://pypi.org/pypi/")
        self.assertEqual(names, ["charset-normalizer", "colorama", "idna",
                                 "tool", "urllib3"])
        url = urlopen.call_args[0][0]
        self.assertEqual(url, "https://pypi.org/pypi/requests/json")

    @mock.patch("repository.urlopen")
    def test_no_dependencies(self, urlopen):
        urlopen.return_value = response({"info": {"requires_dist": None}})
        self.assertEqual(get_dependencies("a", "https://x.org/pypi"), [])

    @mock.patch("repository.urlopen")
    def test_errors(self, urlopen):
        failures = [
            HTTPError("u", 404, "Not Found", {}, None),
            HTTPError("u", 500, "Error", {}, None),
            URLError("нет сети"), TimeoutError("таймаут"),
            io.BytesIO(b"not json"), response({"x": 1}), response([1]),
        ]
        for failure in failures:
            with self.subTest(failure=repr(failure)):
                if isinstance(failure, Exception):
                    urlopen.side_effect = failure
                else:
                    urlopen.side_effect = None
                    urlopen.return_value = failure
                with self.assertRaises(RepositoryError):
                    get_dependencies("a", "https://pypi.org/pypi/")


if __name__ == "__main__":
    unittest.main()

"""Run in this directory using Python 3.10+."""
import sys
import unittest
if sys.argv[1:] == ["--answer"]:
    import answer as solution
elif sys.argv[1:]:
    raise SystemExit("Usage: python check.py [--answer]")
else:
    import work as solution


def event(rid, code, ms, service="shelf", route="/books"):
    return dict(service=service, route=route, request_id=rid, status=code, elapsed_ms=ms)


class Health(unittest.TestCase):
    def test_one_error_one_slow_success(self):
        rows = [event("a",200,20), event("b",200,400), event("c",503,25), event("d",200,40)]
        self.assertEqual(solution.report(rows), (4, .25, "b", []))

    def test_duplicates_and_noise(self):
        rows = [event("a",200,20), event("b",503,400), event("b",503,400),
                event("x",503,999,route="/health"), event("z",200,900,"web")]
        self.assertEqual(solution.report(rows), (2, .5, "b", ["b"]))

    def test_empty_is_unknown(self):
        self.assertEqual(solution.report([]), (0, None, None, []))

    def test_tie_and_threshold(self):
        rows = [event("z",503,300), event("r",500,300), event("a",404,180)]
        self.assertEqual(solution.report(rows), (3, 2/3, "r", ["r","z"]))

    def test_irrelevant_only(self):
        self.assertEqual(solution.report([event("x",200,100,"other")]), (0,None,None,[]))


if __name__ == "__main__":
    unittest.main(argv=[sys.argv[0]], verbosity=2)

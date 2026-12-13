"""Keenable objective forwarding: sent only when non-blank, other channels untouched."""

import importlib
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts" / "channels"))
engine = importlib.import_module("union_search.union_search")
keenable = importlib.import_module("keenable.keenable_search")


def _post_body(**kwargs):
    client = keenable.KeenableSearchClient(api_key="", endpoint=None)
    response = Mock(status_code=200)
    response.json.return_value = {"results": []}
    with patch.object(client.session, "post", return_value=response) as post:
        client.search("langchain", **kwargs)
    return post.call_args.kwargs["json"]


class KeenableObjectiveTests(unittest.TestCase):
    def test_objective_is_trimmed_and_capped(self):
        self.assertEqual(_post_body(objective="  find the release date  ")["objective"], "find the release date")
        self.assertEqual(_post_body(objective="a" * 1500)["objective"], "a" * 1000)

    def test_blank_objective_leaves_request_unchanged(self):
        expected = {"query": "langchain", "max_results": 50}
        self.assertEqual(_post_body(), expected)
        self.assertEqual(_post_body(objective=None), expected)
        self.assertEqual(_post_body(objective="  \n "), expected)

    def test_command_passes_objective_only_to_keenable(self):
        captured = []

        def fake_run(cmd, **_):
            captured.append(cmd)
            return {"results": []}

        with patch.object(engine, "_run_platform_json_command", side_effect=fake_run):
            engine._search_keenable("q", 3, objective="why")
            engine._search_keenable("q", 3)
            engine._search_exa("q", 3)
            baseline_exa = list(captured[-1])
            engine._search_exa("q", 3, objective="why")
            engine._search_tavily("q", 3, objective="why") if hasattr(engine, "_search_tavily") else None
        self.assertEqual(captured[0][captured[0].index("--objective") + 1], "why")
        self.assertNotIn("--objective", captured[1])
        self.assertNotIn("--objective", baseline_exa)
        self.assertEqual(captured[3], baseline_exa)


if __name__ == "__main__":
    unittest.main()

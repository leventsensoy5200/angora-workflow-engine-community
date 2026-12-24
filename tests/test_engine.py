import copy
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "catalog.json"
BRIEF = ROOT / "examples" / "brief.json"

def run(catalog=EXAMPLE, brief=BRIEF):
    return subprocess.run([sys.executable, str(ROOT / "engine.py"), str(catalog), str(brief)], capture_output=True, text=True, timeout=10)

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.catalog = json.loads(EXAMPLE.read_text())
        self.brief = json.loads(BRIEF.read_text())

    def mutated(self, c=None, b=None, raw=None):
        with tempfile.TemporaryDirectory() as t:
            p = pathlib.Path(t)
            (p / "catalog.json").write_text(raw if raw is not None else json.dumps(c if c is not None else self.catalog))
            (p / "brief.json").write_text(json.dumps(b if b is not None else self.brief))
            return run(p/"catalog.json", p/"brief.json")

    def reject(self, result, reason):
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertIn(reason, result.stderr)

    def test_example_order_and_fields(self):
        result = run()
        self.assertEqual(result.returncode, 0, result.stderr)
        plan = json.loads(result.stdout)
        self.assertEqual([x["id"] for x in plan["stages"]], ["define-goal","map-process","write-checks"])
        self.assertTrue(all(x["deliverable"] and x["acceptance"] for x in plan["stages"]))
        self.assertEqual(plan["execution"], "not-executed")
        self.assertNotIn("draft-message", result.stdout)
    
    def test_repeat_is_byte_identical(self):
        self.assertEqual(run().stdout, run().stdout)

    def test_duplicate_skill(self):
        self.catalog["skills"].append(copy.deepcopy(self.catalog["skills"][0]))
        self.reject(self.mutated(c=self.catalog), "DUPLICATE_SKILL")

    def test_missing_dependency(self):
        self.catalog["skills"][0]["requires"] = ["absent"]
        self.reject(self.mutated(c=self.catalog), "UNKNOWN_SKILL")

    def test_cycle(self):
        self.catalog["skills"][0]["requires"] = ["write-checks"]
        self.reject(self.mutated(c=self.catalog), "CYCLE")

    def test_conflict(self):
        self.catalog["skills"][0]["conflicts"] = ["write-checks"]
        self.reject(self.mutated(c=self.catalog), "CONFLICT")

    def test_no_recipe(self):
        self.brief["project_type"] = "not-listed"
        self.reject(self.mutated(b=self.brief), "NO_RECIPE")

    def test_wrong_version(self):
        self.catalog["schema_version"] = 99
        self.reject(self.mutated(c=self.catalog), "SCHEMA_VERSION")

    def test_duplicate_json_key(self):
        self.reject(self.mutated(raw='{"schema_version":1,"schema_version":2}'), "DUPLICATE_JSON_KEY")

    def test_unknown_recipe_skill(self):
        self.catalog["recipes"][0]["skills"].append("absent")
        self.reject(self.mutated(c=self.catalog), "UNKNOWN_SKILL")

    def test_provenance_required(self):
        del self.catalog["skills"][0]["provenance"]
        self.reject(self.mutated(c=self.catalog), "INVALID_FIELDS")

    def test_no_execute_payload(self):
        self.catalog["skills"][0]["command"] = "echo should-not-run"
        self.reject(self.mutated(c=self.catalog), "INVALID_FIELDS")

    def test_no_match_on_tags(self):
        self.brief["tags"] = ["unrelated"]
        self.reject(self.mutated(b=self.brief), "NO_RECIPE")

    def test_explicit_recipe_ambiguity_rejected(self):
        self.catalog["recipes"].append(dict(self.catalog["recipes"][0], id="also-match"))
        self.reject(self.mutated(c=self.catalog), "AMBIGUOUS_RECIPE")

    def test_synthetic_1158_length_dependency_chain(self):
        p = self.catalog["skills"][0]["provenance"]
        n = 1158
        self.catalog["skills"] = [
            {"id": f"fixture-{i:04d}", "title": f"Synthetic {i}",
             "requires": [f"fixture-{i-1:04d}"] if i else [], "conflicts": [],
             "deliverable": "Synthetic output", "acceptance": ["Synthetic check"],
             "provenance": p} for i in range(n)]
        self.catalog["recipes"] = [
            {"id": "load-fixture", "project_type": "workflow",
             "tags": ["planning"], "skills": [f"fixture-{n-1:04d}"]}]
        result = self.mutated(c=self.catalog)
        self.assertEqual(result.returncode, 0, result.stderr)
        stages = json.loads(result.stdout)["stages"]
        self.assertEqual([s["id"] for s in stages], [f"fixture-{i:04d}" for i in range(n)])
        self.assertEqual(result.stdout, self.mutated(c=self.catalog).stdout)

    def test_brief_unknown_field(self):
        self.brief["shell"] = "do not execute"
        self.reject(self.mutated(b=self.brief), "INVALID_FIELDS")

if __name__ == "__main__":
    unittest.main()

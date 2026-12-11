import json
import tempfile
import unittest
from pathlib import Path

from envaudit.audit import SchemaError, audit, load_schema, parse_env
from envaudit.cli import main
from envaudit.store import AuditStore


class ParseEnvTest(unittest.TestCase):
    def test_ignores_comments_and_blanks(self):
        values = parse_env("# note\n\nA=1\n  B = two \n")
        self.assertEqual(values, {"A": "1", "B": "two"})

    def test_strips_matching_quotes(self):
        values = parse_env("A=\"quoted\"\nB='single'\nC=\"mismatch\n")
        self.assertEqual(values["A"], "quoted")
        self.assertEqual(values["B"], "single")
        self.assertEqual(values["C"], "\"mismatch")

    def test_keeps_first_assignment(self):
        self.assertEqual(parse_env("A=1\nA=2\n")["A"], "1")


class SchemaTest(unittest.TestCase):
    def test_list_and_object_forms(self):
        with tempfile.TemporaryDirectory() as tmp:
            list_path = Path(tmp) / "list.json"
            list_path.write_text(json.dumps(["A", "B", "A"]), encoding="utf-8")
            self.assertEqual(load_schema(list_path), ["A", "B"])
            object_path = Path(tmp) / "obj.json"
            object_path.write_text(json.dumps({"required": ["C"]}), encoding="utf-8")
            self.assertEqual(load_schema(object_path), ["C"])

    def test_rejects_invalid_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "bad.json"
            path.write_text(json.dumps(["not a key"]), encoding="utf-8")
            with self.assertRaises(SchemaError):
                load_schema(path)


class AuditTest(unittest.TestCase):
    def test_flags_missing_and_empty(self):
        report = audit({"A": "1", "B": ""}, ["A", "B", "C"])
        self.assertEqual(report.missing, ["C"])
        self.assertEqual(report.empty, ["B"])
        self.assertFalse(report.ok)

    def test_empty_value_is_not_missing(self):
        report = audit({"A": ""}, ["A"])
        self.assertEqual(report.missing, [])
        self.assertEqual(report.empty, ["A"])

    def test_ok_when_all_present(self):
        report = audit({"A": "1"}, ["A"])
        self.assertTrue(report.ok)
        self.assertEqual(report.as_dict()["findings"][0]["status"], "ok")


class StoreTest(unittest.TestCase):
    def test_records_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "audit.sqlite3"
            with AuditStore(db) as store:
                run_id = store.record(audit({"A": ""}, ["A", "B"], ".env", "schema.json"))
                self.assertEqual(run_id, 1)
                latest = store.latest()
                self.assertEqual(latest["missing_count"], 1)
                self.assertEqual(latest["empty_count"], 1)
                self.assertEqual(len(store.history()), 1)


class CliTest(unittest.TestCase):
    def test_exit_codes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env_path = root / ".env"
            schema_path = root / "schema.json"
            env_path.write_text("A=1\n", encoding="utf-8")
            schema_path.write_text(json.dumps(["A"]), encoding="utf-8")
            self.assertEqual(main([str(env_path), str(schema_path)]), 0)
            schema_path.write_text(json.dumps(["A", "B"]), encoding="utf-8")
            self.assertEqual(main([str(env_path), str(schema_path)]), 1)
            self.assertEqual(main([str(root / "missing"), str(schema_path)]), 2)


if __name__ == "__main__":
    unittest.main()

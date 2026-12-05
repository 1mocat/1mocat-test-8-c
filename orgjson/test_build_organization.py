import json
import os
import tempfile
import unittest

import build_organization as bo

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_schema():
    with open(os.path.join(HERE, "schema.json"), encoding="utf-8") as fh:
        return json.load(fh)


class BuildOrganizationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.doc = bo.build(timestamp="2025-01-01T00:00:00Z")

    def test_validates_against_schema(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed")
        jsonschema.validate(self.doc, _load_schema())

    def test_metadata(self):
        meta = self.doc["metadata"]
        self.assertEqual(meta["version"], bo.SCHEMA_VERSION)
        self.assertEqual(meta["timestamp"], "2025-01-01T00:00:00Z")
        self.assertEqual(meta["generator"], bo.GENERATOR)

    def test_all_departments_present_with_members_and_projects(self):
        depts = self.doc["organization"]["departments"]
        self.assertEqual([d["id"] for d in depts],
                         ["D001", "D002", "D003", "D004", "D005"])
        eng = depts[0]
        self.assertEqual(eng["name"], "Engineering")
        self.assertEqual(eng["budget"], 1500000.0)
        self.assertEqual(len(eng["employees"]), 3)
        self.assertEqual(eng["employees"][0]["skills"],
                         ["Python", "Leadership", "Project Management"])
        self.assertEqual(eng["employees"][0]["years_of_service"], 10)
        self.assertEqual([p["name"] for p in eng["projects"]],
                         ["Madrid", "Ferrari"])
        self.assertEqual(eng["projects"][0]["members"],
                         ["D001-E001", "D001-E002", "D001-E003"])
        self.assertEqual(eng["projects"][0]["deadline"], "2025-06-30")

    def test_statistics(self):
        stats = self.doc["statistics"]
        self.assertEqual(stats["totalEmployees"], 12)
        self.assertEqual(stats["averageDepartmentBudget"], 1060000.0)
        self.assertEqual(stats["departmentSizes"]["Engineering"], 3)
        self.assertEqual(stats["departmentSizes"]["Customer Support"], 2)
        self.assertEqual(stats["skillDistribution"]["Python"], 4)
        self.assertEqual(stats["skillDistribution"]["Data Analysis"], 4)
        self.assertEqual(stats["projectStatusDistribution"]["In Progress"], 3)
        self.assertEqual(sum(stats["projectStatusDistribution"].values()), 7)
        # Years: 10+7+12+5+3+8+4+9+6+7+5+11 = 87 over 12 employees.
        self.assertAlmostEqual(stats["averageYearsOfService"], 7.25)

    def test_main_writes_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = os.path.join(tmp, "organization.json")
            self.assertEqual(bo.main(["--out", out]), 0)
            with open(out, encoding="utf-8") as fh:
                written = json.load(fh)
            self.assertEqual(written["organization"]["name"], bo.DEFAULT_ORG_NAME)
            self.assertEqual(len(written["organization"]["departments"]), 5)


if __name__ == "__main__":
    unittest.main()

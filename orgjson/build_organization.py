#!/usr/bin/env python3
"""Build organization.json from the orgjson CSV inputs.

Reads ``data/departments.csv``, ``data/employees.csv`` and ``data/projects.csv``
(relative to this script) and writes ``organization.json`` following
``schema.json``.

Usage:
    python build_organization.py [--out organization.json]
                                 [--org-name NAME] [--founded YYYY-MM-DD]
"""

import argparse
import csv
import json
import os
from collections import Counter
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(HERE, "data")
SCHEMA_VERSION = "1.0.0"
GENERATOR = "orgjson/build_organization.py"

# The input CSVs carry no organization name or founding date, so these
# defaults are used unless overridden on the command line.
DEFAULT_ORG_NAME = "Example Organization"
DEFAULT_FOUNDED = "2000-01-01"


def _read_csv(name):
    with open(os.path.join(DATA_DIR, name), newline="", encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _split(value, sep=";"):
    return [part.strip() for part in value.split(sep) if part.strip()]


def build(org_name=DEFAULT_ORG_NAME, founded=DEFAULT_FOUNDED, timestamp=None):
    dept_rows = _read_csv("departments.csv")
    emp_rows = _read_csv("employees.csv")
    proj_rows = _read_csv("projects.csv")

    # Employees, grouped by department, in input order.
    employees_by_dept = {}
    for row in emp_rows:
        employees_by_dept.setdefault(row["department_id"], []).append({
            "id": row["id"],
            "name": row["name"],
            "position": row["position"],
            "skills": _split(row["skills"]),
            "years_of_service": int(row["years_of_service"]),
        })

    # Projects, grouped by department, in input order.
    projects_by_dept = {}
    for row in proj_rows:
        projects_by_dept.setdefault(row["department_id"], []).append({
            "name": row["name"],
            "status": row["status"],
            "members": _split(row["member_ids"]),
            "deadline": row["deadline"],
        })

    departments = []
    for row in dept_rows:
        dept_id = row["id"]
        departments.append({
            "id": dept_id,
            "name": row["name"],
            "budget": float(row["budget"]),
            "employees": employees_by_dept.get(dept_id, []),
            "projects": projects_by_dept.get(dept_id, []),
        })

    # ---- statistics -------------------------------------------------------
    all_employees = [e for d in departments for e in d["employees"]]
    total_employees = len(all_employees)

    budgets = [d["budget"] for d in departments]
    average_budget = sum(budgets) / len(budgets) if budgets else 0.0

    skill_counter = Counter(s for e in all_employees for s in e["skills"])
    department_sizes = {d["name"]: len(d["employees"]) for d in departments}
    status_counter = Counter(
        p["status"] for d in departments for p in d["projects"]
    )
    average_tenure = (
        sum(e["years_of_service"] for e in all_employees) / total_employees
        if total_employees else 0.0
    )

    if timestamp is None:
        timestamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    return {
        "metadata": {
            "version": SCHEMA_VERSION,
            "timestamp": timestamp,
            "generator": GENERATOR,
        },
        "organization": {
            "name": org_name,
            "founded": founded,
            "departments": departments,
        },
        "statistics": {
            "averageDepartmentBudget": round(average_budget, 2),
            "totalEmployees": total_employees,
            "skillDistribution": dict(sorted(skill_counter.items())),
            "departmentSizes": department_sizes,
            "projectStatusDistribution": dict(sorted(status_counter.items())),
            "averageYearsOfService": round(average_tenure, 2),
        },
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", default=os.path.join(HERE, "organization.json"))
    parser.add_argument("--org-name", default=DEFAULT_ORG_NAME)
    parser.add_argument("--founded", default=DEFAULT_FOUNDED)
    args = parser.parse_args(argv)

    doc = build(org_name=args.org_name, founded=args.founded)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(doc, fh, indent=2, ensure_ascii=False)
        fh.write("\n")
    print(f"Wrote {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

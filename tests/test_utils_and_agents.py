"""Unit tests for DataSentinel utility helpers and agent pure functions."""
from __future__ import annotations

import os
import sys
import unittest
from unittest.mock import patch

import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from agents.ddl_agent import _infer_pg_type, extract_metadata
from agents.dq_agent import _profile_column, _profile_dataframe
from agents.sql_agent import generate_sql_queries
from utils.json_parser import extract_json_from_response
from utils.llm import call_llm
from utils.sql_utils import qualified_table, quote_ident, sanitize_table_name


class TestJsonParser(unittest.TestCase):
    def test_plain_json_object(self):
        self.assertEqual(
            extract_json_from_response('{"rules": [], "pydantic_code": ""}'),
            {"rules": [], "pydantic_code": ""},
        )

    def test_markdown_fenced_json(self):
        text = 'Here is the result:\n```json\n{"key": "value", "num": 42}\n```\nDone.'
        self.assertEqual(extract_json_from_response(text), {"key": "value", "num": 42})

    def test_extra_prose_and_nested_braces(self):
        text = 'Output: {"outer": {"inner": "a}b"}, "msg": "quote \\"here\\""} trailing text'
        parsed = extract_json_from_response(text)
        self.assertEqual(parsed, {"outer": {"inner": "a}b"}, "msg": 'quote "here"'})

    def test_empty_and_invalid(self):
        self.assertIsNone(extract_json_from_response(""))
        self.assertIsNone(extract_json_from_response("   "))
        self.assertIsNone(extract_json_from_response("not json at all"))
        self.assertIsNone(extract_json_from_response("[1, 2, 3]"))


class TestSqlUtils(unittest.TestCase):
    def test_quote_ident_simple_and_special(self):
        self.assertEqual(quote_ident("sales_data"), "sales_data")
        self.assertEqual(quote_ident("Student Name"), '"Student Name"')
        self.assertEqual(quote_ident("student-dataset"), '"student-dataset"')
        self.assertEqual(quote_ident("UserId"), '"UserId"')
        self.assertEqual(quote_ident("select"), '"select"')
        self.assertEqual(quote_ident('bad"name'), '"bad""name"')

    def test_qualified_table(self):
        self.assertEqual(qualified_table("bronze", "sales", "_bronze"), "bronze.sales_bronze")
        self.assertEqual(
            qualified_table("silver", "my-data copy", "_silver"),
            'silver."my-data copy_silver"',
        )

    def test_sanitize_table_name(self):
        self.assertEqual(sanitize_table_name("Sales Data (2026).csv"), "sales_data_2026")
        self.assertEqual(sanitize_table_name("123_records.csv"), "t_123_records")
        self.assertEqual(sanitize_table_name("   ---  "), "dataset")


class TestAgentsPureLogic(unittest.TestCase):
    def test_infer_pg_type(self):
        self.assertEqual(_infer_pg_type(pd.Series([1, 2, 3])), "BIGINT")
        self.assertEqual(_infer_pg_type(pd.Series([1.5, 2.0])), "DOUBLE PRECISION")
        self.assertEqual(_infer_pg_type(pd.Series([True, False])), "BOOLEAN")
        self.assertEqual(_infer_pg_type(pd.Series(["10", "20", "30"])), "BIGINT")
        self.assertEqual(_infer_pg_type(pd.Series(["10.5", "20.1"])), "DOUBLE PRECISION")
        self.assertEqual(_infer_pg_type(pd.Series(["alice", "bob"])), "TEXT")

    def test_extract_metadata(self):
        df = pd.DataFrame({"id": [1, 2], "score": [9.5, None], "name": ["a", "b"]})
        meta = extract_metadata(df)
        self.assertEqual(len(meta), 3)
        by_col = {m["column"]: m for m in meta}
        self.assertFalse(by_col["id"]["nullable"])
        self.assertTrue(by_col["score"]["nullable"])
        self.assertEqual(by_col["name"]["pg_type"], "TEXT")

    def test_profile_dataframe(self):
        df = pd.DataFrame({"age": [10, 20, None], "city": ["NY", "LA", "NY"]})
        profiles = _profile_dataframe(df)
        self.assertEqual(len(profiles), 2)
        age_profile = _profile_column(df["age"])
        self.assertEqual(age_profile["null_count"], 1)
        self.assertEqual(age_profile["min"], 10.0)
        self.assertEqual(age_profile["max"], 20.0)

    def test_generate_sql_queries_parses_fenced_llm_output(self):
        fake_response = (
            "```json\n"
            '{"bronze_to_silver_sql": "INSERT INTO silver.t_silver SELECT id FROM bronze.t_bronze;", '
            '"failed_records_sql": "SELECT id FROM bronze.t_bronze WHERE id IS NULL;", '
            '"stats_sql": "SELECT 1 AS total_records;"}\n'
            "```"
        )
        metadata = [{"column": "id", "pg_type": "BIGINT", "nullable": False}]
        with patch("agents.sql_agent.call_llm", return_value=fake_response):
            result = generate_sql_queries("t", [], metadata)
        self.assertEqual(result["not_null_cols"], ["id"])
        self.assertIn("INSERT INTO", result["bronze_to_silver_sql"])

    def test_unknown_llm_provider_raises(self):
        with patch.dict(os.environ, {"LLM_PROVIDER": "unsupported_provider"}):
            with self.assertRaises(ValueError):
                call_llm("hello")


if __name__ == "__main__":
    unittest.main()

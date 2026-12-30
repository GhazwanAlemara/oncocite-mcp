"""Offline unit tests for oncocite-mcp."""
from __future__ import annotations

import json
import unittest
from unittest.mock import MagicMock, patch

from oncocite_mcp.cli import _handle_mcp_message
from oncocite_mcp.client import OncoCiteClient, normalize_nct_id, parse_clinical_query


class TestOncoCiteMcp(unittest.TestCase):
    def test_parse_clinical_query_order_matters(self) -> None:
        pfs = parse_clinical_query("Phase III NSCLC progression-free survival")
        self.assertEqual(pfs, {"endpoint": "progression_free_survival", "phase": "PHASE3", "condition": "nsclc"})
        orr = parse_clinical_query("phase 2 breast cancer objective response rate")
        self.assertEqual(orr, {"endpoint": "objective_response", "phase": "PHASE2", "condition": "breast"})

    def test_normalize_nct_id_validation(self) -> None:
        self.assertEqual(normalize_nct_id("nct01234337"), "NCT01234337")
        with self.assertRaises(ValueError):
            normalize_nct_id("BAD_ID")

    def test_mcp_initialize_and_tools_list(self) -> None:
        client = OncoCiteClient()
        init_res = _handle_mcp_message({"jsonrpc": "2.0", "id": 1, "method": "initialize"}, client)
        self.assertEqual(init_res["result"]["serverInfo"]["name"], "oncocite-mcp")
        list_res = _handle_mcp_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"}, client)
        names = [t["name"] for t in list_res["result"]["tools"]]
        self.assertEqual(names, ["oncocite_ask", "oncocite_trial", "oncocite_stats"])

    def test_mcp_tools_call_uses_client(self) -> None:
        client = OncoCiteClient()
        mock_stats = {"trials": 11060, "outcome_cells": 1864728}
        with patch.object(client, "stats", return_value=mock_stats):
            res = _handle_mcp_message({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "oncocite_stats", "arguments": {}}}, client)
        self.assertFalse(res["result"]["isError"])
        self.assertEqual(json.loads(res["result"]["content"][0]["text"]), mock_stats)

    def test_mcp_unknown_tool_errors_loud(self) -> None:
        client = OncoCiteClient()
        res = _handle_mcp_message({"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "missing_tool", "arguments": {}}}, client)
        self.assertEqual(res["error"]["code"], -32601)


if __name__ == "__main__":
    unittest.main()

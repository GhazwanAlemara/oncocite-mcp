"""Stdlib HTTP client & deterministic offline query parser for OncoCite (oncocite.com)."""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Optional

DEFAULT_BASE_URL = "https://oncocite.com"

ENDPOINTS: Dict[str, List[str]] = {
    "progression_free_survival": ["progression free", "progression-free", "pfs"],
    "overall_survival": ["overall survival", "os", "survival"],
    "objective_response": ["objective response", "response rate", "orr", "respond"],
    "disease_control": ["disease control", "dcr"],
    "duration_of_response": ["duration of response", "dor"],
    "adverse_event": ["adverse event", "adverse", "safety", "toxicity", "serious"],
    "quality_of_life": ["quality of life", "qol"],
}

PHASES: Dict[str, List[str]] = {
    "PHASE3": ["phase 3", "phase iii", "phase3"],
    "PHASE2": ["phase 2", "phase ii", "phase2"],
    "PHASE1": ["phase 1", "phase i", "phase1"],
}

CONDITIONS: List[str] = [
    "breast", "lung", "nsclc", "melanoma", "colorectal", "pancrea", "prostate",
    "ovarian", "gastric", "liver", "hepatocellular", "renal", "kidney", "thyroid",
    "myeloma", "lymphoma", "leukemia", "leukaemia", "glioblastoma", "head and neck",
    "cervical", "bladder", "urothelial", "sarcoma", "esophageal", "oesophageal",
]

SAMPLE_DEMO_PAYLOAD: Dict[str, Any] = {
    "mode": "offline_demo",
    "query": "phase 3 breast cancer overall survival",
    "parsed": {"endpoint": "overall_survival", "phase": "PHASE3", "condition": "breast"},
    "note": "Offline illustrative sample matching OncoCite API schema; run 'oncocite-mcp ask' for live ClinicalTrials.gov records.",
    "results": [
        {
            "nct_id": "NCT01234337",
            "phase": "PHASE3",
            "condition": "Breast Cancer",
            "endpoint": "overall_survival",
            "citation": "https://clinicaltrials.gov/study/NCT01234337",
        }
    ],
    "hosted_api": "https://oncocite.com",
}


def parse_clinical_query(query: str) -> Dict[str, Optional[str]]:
    """Deterministically extract endpoint, phase, and condition from a benchmark query."""
    if not query or not query.strip():
        raise ValueError("Query must be a non-empty string.")
    low = query.lower()
    endpoint = next(
        (k for k, syns in ENDPOINTS.items() if any(re.search(rf"\b{re.escape(s)}\b", low) for s in syns)),
        None,
    )
    phase = next((k for k, syns in PHASES.items() if any(s in low for s in syns)), None)
    condition = next((c for c in CONDITIONS if c in low), None)
    return {"endpoint": endpoint, "phase": phase, "condition": condition}


def normalize_nct_id(nct_id: str) -> str:
    clean = (nct_id or "").strip().upper()
    if not re.fullmatch(r"NCT\d{6,10}", clean):
        raise ValueError(f"Invalid NCT trial identifier: {nct_id!r} (expected format NCT01234567)")
    return clean


class OncoCiteClient:
    """Zero-dependency HTTP client for https://oncocite.com public & authenticated endpoints."""

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        api_token: Optional[str] = None,
        timeout: float = 20.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.api_token = api_token if api_token is not None else os.environ.get("ONCOCITE_API_TOKEN")
        self.timeout = timeout

    def _get_json(self, path: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        url = f"{self.base_url}{path}"
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {
            "Accept": "application/json",
            "User-Agent": "oncocite-mcp/1.0.0",
        }
        if self.api_token:
            headers["Authorization"] = f"Bearer {self.api_token.strip()}"
        req = urllib.request.Request(url, headers=headers, method="GET")
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            body = err.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"OncoCite API HTTP {err.code}: {body[:300]}") from err

    def ask(self, query: str, limit: int = 10, verify: bool = False) -> Dict[str, Any]:
        if not query or not query.strip():
            raise ValueError("Query must be non-empty.")
        safe_limit = max(1, min(int(limit), 50))
        return self._get_json("/api/ask", {"q": query.strip(), "limit": safe_limit, "verify": str(bool(verify)).lower()})

    def trial(self, nct_id: str) -> Dict[str, Any]:
        clean = normalize_nct_id(nct_id)
        return self._get_json(f"/api/trial/{clean}")

    def stats(self) -> Dict[str, Any]:
        return self._get_json("/api/stats")

"""LLM-backed structured guidance for the DT evaluation framework.

Supports free backends (tried in order when configured):
  1. Groq  — GROQ_API_KEY  (https://console.groq.com)
  2. Google Gemini — GEMINI_API_KEY or GOOGLE_API_KEY
  3. OpenAI-compatible endpoint — OPENAI_API_KEY + OPENAI_BASE_URL
     (works with Groq, OpenRouter free models, local vLLM, etc.)
  4. Deterministic fallback when no key is available
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import urllib.error
import urllib.request
from typing import Any

from framework import unmet_improvement_candidates


def _secret(name: str, default: str | None = None) -> str | None:
    """Read from env first, then Streamlit Cloud secrets."""
    val = os.getenv(name)
    if val:
        return val
    try:
        import streamlit as st

        secrets = getattr(st, "secrets", None)
        if secrets is not None and name in secrets:
            return str(secrets[name])
    except Exception:
        pass
    return default


SYSTEM_PROMPT = """You are an expert advisor for a healthcare Digital Twin (DT) multicriteria evaluation framework.

You help users interpret their assessment. Speak in plain language. Do not invent checks the user did not mark. Do not claim a tier is Met unless all of its core checks are satisfied (reported or independently verified). When relevant, distinguish evidence that was only reported by developers from evidence that was independently verified.

Produce exactly three sections as JSON with keys:
1. "profile_summary": string — three or four sentences. Cover what the twin is, its level, its maturity, its strongest evidence, and its main gap.
2. "score_explanations": object — keys T1,T2,T3,T4,T5,V,R,E. Each value is 1–3 plain-language sentences explaining why that score is Met / Partly met / Not met (tiers) or why the trust count is what it is. Mention concrete missing or present checks by name, not only codes.
3. "next_steps": array of 3–5 objects with keys "rank" (int), "action" (string), "check_id" (string), "rationale" (string). Order by impact then effort. Prefer improvements that complete a partly-met tier or close the main evidence gap. Each action must cite the check it would satisfy (e.g. "4c").

Example tone:
- "This is a patient-level digital model tested on real data with a baseline comparison. Its main gap is uncalibrated uncertainty."
- "T3 is only partly met because your model outputs probabilities but doesn't check whether they are well calibrated."
- "1. Compare your classifier with a simple baseline (4c): this alone would complete T4."

Return ONLY valid JSON. No markdown fences."""


def _http_json(url: str, headers: dict[str, str], payload: dict[str, Any], timeout: int = 90) -> dict[str, Any]:
    """POST JSON. Prefer curl when available — urllib is often Cloudflare-blocked (403/1010)."""
    merged = {
        "Content-Type": "application/json",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36",
        **headers,
    }
    body = json.dumps(payload)

    # curl path (reliable on this network)
    curl_cmd = [
        "curl", "-sS", "-X", "POST", url,
        "--max-time", str(timeout),
        "-H", f"Content-Type: {merged['Content-Type']}",
        "-H", f"User-Agent: {merged['User-Agent']}",
    ]
    for k, v in headers.items():
        curl_cmd.extend(["-H", f"{k}: {v}"])
    curl_cmd.extend(["-d", body, "-w", "\n%{http_code}"])
    try:
        completed = subprocess.run(curl_cmd, capture_output=True, text=True, timeout=timeout + 5)
        if completed.returncode == 0 and completed.stdout.strip():
            *lines, code = completed.stdout.rsplit("\n", 1)
            text = "\n".join(lines)
            if code.strip().isdigit() and int(code) >= 400:
                raise urllib.error.HTTPError(url, int(code), text, hdrs=None, fp=None)
            return json.loads(text)
    except (FileNotFoundError, subprocess.TimeoutExpired, json.JSONDecodeError):
        pass

    req = urllib.request.Request(
        url,
        data=body.encode("utf-8"),
        headers=merged,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _extract_json(text: str) -> dict[str, Any]:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", text, re.DOTALL)
        if not m:
            raise
        return json.loads(m.group(0))


def _user_payload(result: dict[str, Any]) -> str:
    compact = {
        "twin": result["assessment"],
        "maturity": result["maturity"],
        "evidence_checks": f"{result['evidence_done']}/{result['evidence_total']}",
        "evidence_source_counts": {
            "reported_by_developers": result.get("n_reported", 0),
            "independently_verified": result.get("n_verified", 0),
        },
        "tiers": [
            {
                "id": t["id"],
                "name": t["name"],
                "status": t["status_label"],
                "satisfied": [
                    {
                        "id": c["id"],
                        "label": c["label"],
                        "core": c["core"],
                        "evidence": c.get("evidence_label", c.get("evidence", "")),
                    }
                    for c in t["checks"]
                    if c["satisfied"]
                ],
                "missing": [
                    {"id": c["id"], "label": c["label"], "core": c["core"]}
                    for c in t["checks"]
                    if not c["satisfied"]
                ],
            }
            for t in result["tiers"]
        ],
        "trust": [
            {
                "id": g["id"],
                "name": g["name"],
                "score": f"{g['score']}/{g['total']}",
                "satisfied": [
                    {
                        "id": c["id"],
                        "label": c["label"],
                        "evidence": c.get("evidence_label", c.get("evidence", "")),
                    }
                    for c in g["checks"]
                    if c["satisfied"]
                ],
                "missing": [{"id": c["id"], "label": c["label"]} for c in g["checks"] if not c["satisfied"]],
            }
            for g in result["trust"]
        ],
        "suggested_priority_checks": unmet_improvement_candidates(result)[:8],
    }
    return (
        "Here is the completed DT assessment. Write structured guidance as specified.\n\n"
        + json.dumps(compact, indent=2)
    )


def available_backends() -> list[dict[str, str]]:
    backends = []
    if _secret("GROQ_API_KEY"):
        # Current Groq free-tier chat models (llama-3.3 ids were retired on many accounts).
        backends.append(
            {
                "id": "groq",
                "label": "Groq (GPT-OSS 20B)",
                "model": _secret("GROQ_MODEL", "openai/gpt-oss-20b") or "openai/gpt-oss-20b",
            }
        )
    if _secret("GEMINI_API_KEY") or _secret("GOOGLE_API_KEY"):
        backends.append({"id": "gemini", "label": "Google Gemini Flash", "model": "gemini-2.0-flash"})
    if _secret("OPENAI_API_KEY"):
        base = _secret("OPENAI_BASE_URL", "https://api.openai.com/v1") or "https://api.openai.com/v1"
        model = _secret("OPENAI_MODEL", "gpt-4o-mini") or "gpt-4o-mini"
        backends.append({"id": "openai", "label": f"OpenAI-compatible ({model})", "model": model, "base": base})
    backends.append({"id": "local", "label": "Built-in (no API key)", "model": "deterministic"})
    return backends


def _chat_openai_compatible(base_url: str, api_key: str, model: str, system: str, user: str) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    payload: dict[str, Any] = {
        "model": model,
        "temperature": 0.3,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    # Prefer JSON mode when the provider supports it; retry without if rejected.
    try:
        data = _http_json(
            url,
            {"Authorization": f"Bearer {api_key}"},
            {**payload, "response_format": {"type": "json_object"}},
        )
    except urllib.error.HTTPError as exc:
        if exc.code not in (400, 404):
            raise
        data = _http_json(url, {"Authorization": f"Bearer {api_key}"}, payload)
    return data["choices"][0]["message"]["content"]


def _chat_groq(system: str, user: str, model: str) -> str:
    key = _secret("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is not set")
    return _chat_openai_compatible(
        "https://api.groq.com/openai/v1",
        key,
        model,
        system,
        user,
    )


def _chat_gemini(system: str, user: str, model: str) -> str:
    key = _secret("GEMINI_API_KEY") or _secret("GOOGLE_API_KEY")
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        f"?key={key}"
    )
    data = _http_json(
        url,
        {},
        {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": user}]}],
            "generationConfig": {
                "temperature": 0.3,
                "responseMimeType": "application/json",
            },
        },
    )
    parts = data["candidates"][0]["content"]["parts"]
    return "".join(p.get("text", "") for p in parts)


def deterministic_guidance(result: dict[str, Any]) -> dict[str, Any]:
    """Rule-based guidance when no LLM key is configured."""
    a = result["assessment"]
    name = a["name"] or "This twin"
    level = a["level"].lower()
    mat = result["maturity"]

    met = [t for t in result["tiers"] if t["status"] == "met"]
    part = [t for t in result["tiers"] if t["status"] == "part"]
    not_met = [t for t in result["tiers"] if t["status"] == "not"]

    strongest = (
        f"Strongest evidence is {met[-1]['id']} ({met[-1]['name'].lower()})"
        if met
        else (
            f"Partial evidence exists in {part[0]['id']}"
            if part
            else "No evidence tiers are met yet"
        )
    )
    gap = not_met[0] if not_met else (part[0] if part else None)
    gap_sentence = (
        f"Its main gap is {gap['id']} ({gap['name'].lower()})."
        if gap
        else "Evidence coverage is comparatively strong across T1–T5."
    )

    profile = (
        f"{name} is a {level}-level {mat.lower()}. "
        f"It updates {a['frequency'].lower()} with "
        f"{'standards-based ' if a['standards'] else ''}data flowing "
        f"{result['direction_label'].lower()}. "
        f"{strongest}. {gap_sentence}"
    )

    explanations: dict[str, str] = {}
    for t in result["tiers"]:
        sat = ", ".join(f"{c['id']} ({c['label']})" for c in t["checks"] if c["satisfied"]) or "none"
        miss_core = [c for c in t["checks"] if c["core"] and not c["satisfied"]]
        miss = ", ".join(f"{c['id']} ({c['label']})" for c in miss_core) or "no remaining core checks"
        if t["status"] == "met":
            explanations[t["id"]] = (
                f"{t['id']} is met because all core checks are satisfied "
                f"({sat})."
            )
        elif t["status"] == "part":
            explanations[t["id"]] = (
                f"{t['id']} is only partly met: you have {sat}, but still need "
                f"core work on {miss}."
            )
        else:
            explanations[t["id"]] = (
                f"{t['id']} is not met — none of its checks are ticked yet. "
                f"Start with core items such as {miss}."
            )

    for g in result["trust"]:
        sat = ", ".join(f"{c['id']} ({c['label']})" for c in g["checks"] if c["satisfied"]) or "none"
        miss = ", ".join(f"{c['id']} ({c['label']})" for c in g["checks"] if not c["satisfied"]) or "none"
        explanations[g["id"]] = (
            f"{g['name']} scores {g['score']}/{g['total']}. "
            f"Present: {sat}. Still open: {miss}."
        )

    steps = []
    for i, c in enumerate(unmet_improvement_candidates(result)[:5], start=1):
        unlock = (
            f" this alone would complete {c['group']}."
            if c.get("unlocks_tier")
            else f" this strengthens {c['group']} ({c['group_name']})."
        )
        steps.append(
            {
                "rank": i,
                "action": f"{c['label']} ({c['check_id']})",
                "check_id": c["check_id"],
                "rationale": unlock.strip(),
            }
        )

    return {
        "profile_summary": profile,
        "score_explanations": explanations,
        "next_steps": steps,
        "backend": "local",
        "model": "deterministic",
    }


def generate_guidance(result: dict[str, Any], backend_id: str | None = None) -> dict[str, Any]:
    backends = {b["id"]: b for b in available_backends()}
    if backend_id is None:
        backend_id = next(b["id"] for b in available_backends() if b["id"] != "local") if len(available_backends()) > 1 else "local"
    if backend_id == "local" or backend_id not in backends:
        out = deterministic_guidance(result)
        return out

    system = SYSTEM_PROMPT
    user = _user_payload(result)
    model = backends[backend_id]["model"]

    try:
        if backend_id == "groq":
            raw = _chat_groq(system, user, model)
        elif backend_id == "gemini":
            raw = _chat_gemini(system, user, model)
        elif backend_id == "openai":
            api_key = _secret("OPENAI_API_KEY")
            if not api_key:
                raise RuntimeError("OPENAI_API_KEY is not set")
            raw = _chat_openai_compatible(
                backends[backend_id].get(
                    "base",
                    _secret("OPENAI_BASE_URL", "https://api.openai.com/v1") or "https://api.openai.com/v1",
                ),
                api_key,
                model,
                system,
                user,
            )
        else:
            return deterministic_guidance(result)

        parsed = _extract_json(raw)
        parsed["backend"] = backend_id
        parsed["model"] = model
        # Ensure required keys exist
        if "profile_summary" not in parsed or "score_explanations" not in parsed or "next_steps" not in parsed:
            raise ValueError("LLM response missing required keys")
        return parsed
    except (urllib.error.URLError, urllib.error.HTTPError, KeyError, ValueError, json.JSONDecodeError, TimeoutError) as exc:
        fallback = deterministic_guidance(result)
        fallback["warning"] = f"LLM call failed ({exc}); showing built-in guidance instead."
        return fallback

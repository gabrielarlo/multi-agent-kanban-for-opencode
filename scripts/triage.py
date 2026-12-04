#!/usr/bin/env python3
"""Planner-only triage: classify task cards as FEAT/BUG/SPIKE.

Guards: only kanban-planner may set Type; skip if Type already set.
Classification: Laya-first, Jev fallback on unavailable or confidence < 0.60;
take higher-confidence result. Below 0.60 after fallback -> no guess.
"""
import re

VALID_TYPES = {"FEAT", "BUG", "SPIKE"}
PLANNER_AGENT = "kanban-planner"
CONFIDENCE_THRESHOLD = 0.60


def get_type(text):
    m = re.search(r"(?m)^-\s*Type:[ \t]*(.*)$", text)
    return (m.group(1).strip() if m else "")


def can_triage(text, agent):
    """Planner-only, only when Type is empty."""
    if agent != PLANNER_AGENT:
        return False, "not planner"
    current = get_type(text)
    if current in VALID_TYPES:
        return False, "already typed"
    if current:
        return False, "unknown type set"
    return True, "ok"


def _laya_choice(resp):
    # Expected: {"answers":{"type":{"choice":"FEAT","confidence":0.8,...}}}
    if not isinstance(resp, dict):
        return None, 0.0
    answers = resp.get("answers") or {}
    # accept any single choice answer
    for v in answers.values():
        if isinstance(v, dict) and v.get("type") == "choice":
            choice = str(v.get("choice", "")).upper()
            conf = float(v.get("confidence", 0.0) or 0.0)
            if choice in VALID_TYPES:
                return choice, conf
    return None, 0.0


def _jev_choice(resp):
    # Expected: {"type":"choice","choice":"FEAT","confidence":0.7,...}
    if not isinstance(resp, dict):
        return None, 0.0
    choice = str(resp.get("choice", "")).upper()
    conf = float(resp.get("confidence", 0.0) or 0.0)
    if choice in VALID_TYPES:
        return choice, conf
    return None, 0.0


def classify(title, goal, ac, laya_decide, jev_decide):
    """Return (ttype|None, evidence_dict).

    laya_decide/jev_decide are callables injected for testability.
    Each may raise or return an invalid response to signal unavailability.
    """
    state = "Title: %s\nGoal: %s\nAcceptance criteria: %s" % (
        title, goal, "; ".join(ac) if isinstance(ac, list) else ac)
    question = {
        "type": {
            "type": "choice",
            "instructions": "Classify this task card as FEAT, BUG, or SPIKE.",
            "criteria": {
                "FEAT": "New capability or user-visible feature",
                "BUG": "Defect fix or incorrect behavior",
                "SPIKE": "Investigation, research, or uncertainty-reduction task",
            },
        }
    }
    evidence = {"laya": None, "jev": None, "chosen": None}

    laya_choice, laya_conf = None, 0.0
    try:
        laya_resp = laya_decide(state=state, questions=question)
        laya_choice, laya_conf = _laya_choice(laya_resp)
        evidence["laya"] = {"choice": laya_choice, "confidence": laya_conf}
    except Exception as ex:
        evidence["laya"] = {"error": str(ex)}

    if laya_choice and laya_conf >= CONFIDENCE_THRESHOLD:
        evidence["chosen"] = {"source": "laya", "choice": laya_choice, "confidence": laya_conf}
        return laya_choice, evidence

    jev_choice, jev_conf = None, 0.0
    try:
        jev_resp = jev_decide(
            state=state,
            options={
                "FEAT": "New capability or user-visible feature",
                "BUG": "Defect fix or incorrect behavior",
                "SPIKE": "Investigation, research, or uncertainty-reduction task",
            },
            instructions="Classify this task card as FEAT, BUG, or SPIKE.",
        )
        jev_choice, jev_conf = _jev_choice(jev_resp)
        evidence["jev"] = {"choice": jev_choice, "confidence": jev_conf}
    except Exception as ex:
        evidence["jev"] = {"error": str(ex)}

    # take higher-confidence valid result
    candidates = []
    if laya_choice:
        candidates.append(("laya", laya_choice, laya_conf))
    if jev_choice:
        candidates.append(("jev", jev_choice, jev_conf))
    if not candidates:
        evidence["chosen"] = None
        return None, evidence
    source, choice, conf = max(candidates, key=lambda c: c[2])
    if conf < CONFIDENCE_THRESHOLD:
        evidence["chosen"] = {"source": source, "choice": choice, "confidence": conf, "below_threshold": True}
        return None, evidence
    evidence["chosen"] = {"source": source, "choice": choice, "confidence": conf}
    return choice, evidence


def set_type_in_text(text, ttype):
    if ttype not in VALID_TYPES:
        raise ValueError("invalid type: %r" % (ttype,))
    line = "- Type: %s" % ttype
    if re.search(r"(?m)^-\s*Type:", text):
        return re.sub(r"(?m)^-\s*Type:.*$", line, text, count=1)
    # insert after State if missing
    m = re.search(r"(?m)^(-\s*State:.*)$", text)
    if m:
        return text[:m.end()] + "\n" + line + text[m.end():]
    return line + "\n" + text


def apply_type(path, ttype, agent):
    """Write Type to card. Enforces planner-only + no-retriage guard."""
    with open(path) as f:
        text = f.read()
    ok, reason = can_triage(text, agent)
    if not ok:
        return False, reason
    new_text = set_type_in_text(text, ttype)
    with open(path, "w") as f:
        f.write(new_text)
    return True, "ok"

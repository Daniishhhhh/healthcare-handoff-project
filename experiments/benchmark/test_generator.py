"""Tests for generator.py.  Run: python -m unittest -v test_generator

The clinical limits below are a second, separately typed table by the same
author (a language model) as the generator.  They catch slips between the two;
they are not independent clinical validation.
"""
import collections
import json
import os
import re
import subprocess
import sys
import unittest
from datetime import datetime, timedelta

sys.dont_write_bytecode = True
import generator as G

HERE = os.path.dirname(os.path.abspath(__file__))
SEED, N_PER_FAULT, N_CLEAN = 1, 200, 600

# drug: (acceptable single doses, acceptable routes, acceptable frequency codes)
FORMULARY = {
    "co-amoxiclav": ({"1.2 g"}, {"iv"}, {"tds", "q8h"}),
    "clarithromycin": ({"500 mg"}, {"po"}, {"bd"}),
    "prednisolone": ({"30 mg", "40 mg"}, {"po"}, {"od"}),
    "salbutamol": ({"5 mg"}, {"neb"}, {"q4h"}),
    "doxycycline": ({"100 mg"}, {"po"}, {"od"}),
    "apixaban": ({"5 mg", "10 mg"}, {"po"}, {"bd"}),
    "aspirin": ({"75 mg", "300 mg"}, {"po", "pr"}, {"od"}),
    "ticagrelor": ({"90 mg"}, {"po"}, {"bd"}),
    "atorvastatin": ({"20 mg", "80 mg"}, {"po"}, {"on"}),
    "fondaparinux": ({"2.5 mg"}, {"sc"}, {"od"}),
    "bisoprolol": ({"5 mg"}, {"po"}, {"od"}),
    "furosemide": ({"80 mg"}, {"iv"}, {"bd"}),
    "spironolactone": ({"25 mg"}, {"po"}, {"od"}),
    "ramipril": ({"2.5 mg", "5 mg"}, {"po"}, {"od"}),
    "metformin": ({"500 mg", "1 g"}, {"po"}, {"bd"}),
    "sodium chloride 0.9%": ({"1 L"}, {"iv"}, {"q6h", "q8h", "q12h"}),
    "sodium chloride 0.9% with potassium chloride 20 mmol": ({"1 L"}, {"iv"}, {"q4h"}),
    "calcium gluconate 10%": ({"30 mL"}, {"iv"}, {"stat"}),
    "soluble insulin": ({"10 units"}, {"iv"}, {"stat"}),
    "soluble insulin infusion": ({"6 units/h"}, {"iv"}, {"inf"}),
    "pantoprazole": ({"80 mg"}, {"iv"}, {"stat"}),
    "piperacillin-tazobactam": ({"4.5 g"}, {"iv"}, {"q6h"}),
    "Hartmann's solution": ({"500 mL"}, {"iv"}, {"stat"}),
    "amlodipine": ({"5 mg", "10 mg"}, {"po"}, {"od"}),
    "vancomycin": ({"1 g"}, {"iv"}, {"bd"}),
    "gentamicin": ({"360 mg"}, {"iv"}, {"od"}),
    "warfarin": ({"3 mg"}, {"po"}, {"od"}),
    "phytomenadione (vitamin K)": ({"1 mg"}, {"po"}, {"stat"}),
    "meropenem": ({"1 g"}, {"iv"}, {"q8h"}),
    "filgrastim": ({"300 micrograms"}, {"sc"}, {"od"}),
    "methotrexate": ({"20 mg"}, {"po"}, {"weekly"}),
    "folic acid": ({"5 mg"}, {"po"}, {"weekly"}),
    "levetiracetam": ({"500 mg"}, {"po"}, {"bd"}),
    "chlordiazepoxide": ({"30 mg"}, {"po"}, {"qds"}),
    "thiamine (Pabrinex)": ({"2 pairs"}, {"iv"}, {"tds"}),
    "enoxaparin": ({"40 mg"}, {"sc"}, {"od"}),
    "tacrolimus": ({"4 mg"}, {"po"}, {"bd"}),
    "paracetamol": ({"1 g"}, {"po", "iv"}, {"qds"}),
    "oxycodone": ({"2.5 mg"}, {"po"}, {"prn:"}),
    "morphine": ({"5 mg"}, {"iv"}, {"prn:"}),
    "cyclizine": ({"50 mg"}, {"iv"}, {"prn:"}),
    "bendroflumethiazide": ({"2.5 mg"}, {"po"}, {"od"}),
    "nitrofurantoin": ({"100 mg"}, {"po"}, {"bd"}),
    "amitriptyline": ({"25 mg"}, {"po"}, {"on"}),
    "acetylcysteine": ({"10.5 g"}, {"iv"}, {"inf"}),
    "flucloxacillin": ({"1 g"}, {"iv"}, {"qds"}),
    "ceftriaxone": ({"2 g"}, {"iv"}, {"od"}),
    "labetalol": ({"200 mg"}, {"po"}, {"bd"}),
    "lithium carbonate": ({"800 mg"}, {"po"}, {"on"}),
    "co-careldopa": ({"125 mg"}, {"po"}, {"qds"}),
    "omeprazole": ({"20 mg"}, {"po"}, {"od"}),
    "senna": ({"15 mg"}, {"po"}, {"on"}),
    "ondansetron": ({"4 mg"}, {"iv"}, {"prn:"}),
    "nicotine patch": ({"14 mg"}, {"top"}, {"od"}),
}
ALLERGY_FORBIDS = {
    "penicillin": {"co-amoxiclav", "piperacillin-tazobactam", "flucloxacillin", "ceftriaxone", "meropenem"},
    "cefalexin": {"co-amoxiclav", "piperacillin-tazobactam", "flucloxacillin", "ceftriaxone", "meropenem"},
    "erythromycin": {"clarithromycin"}, "aspirin": {"aspirin"}, "ibuprofen": {"aspirin"},
    "codeine": {"morphine", "oxycodone"}, "trimethoprim": set(), "sulfasalazine": set(), "phenytoin": set(),
    "iodinated contrast": set(), "latex": set(), "chlorhexidine": set(), "adhesive dressings": {"nicotine patch"},
    "kiwi fruit": set(),
}
FREQ_WORDS = {"once daily": "od", "BD": "bd", "twice daily": "bd", "TDS": "tds", "three times daily": "tds",
              "QDS": "qds", "four times daily": "qds", "q4h": "q4h", "every 4 hours": "q4h", "q6h": "q6h",
              "every 6 hours": "q6h", "q8h": "q8h", "every 8 hours": "q8h", "q12h": "q12h", "every 12 hours": "q12h",
              "at night": "on", "once weekly": "weekly", "once a week": "weekly", "STAT": "stat",
              "once, immediately": "stat", "continuous infusion": "inf"}
ROUTE_WORDS = {"PO": "po", "oral": "po", "IV": "iv", "intravenous": "iv", "SC": "sc", "subcutaneous": "sc",
               "PR": "pr", "rectal": "pr", "nebulised": "neb", "topical": "top"}
REVIEW_WINDOW_HOURS = {"UNSTABLE": 4, "WATCHER": 12, "STABLE": 36}
TEAM_DAYS = 8
ITEM_TYPES = {"LAB_TEST", "MEDICATION", "FOLLOW_UP", "MONITORING", "CONSULTATION", "OTHER"}
FILLER = re.compile(r"as per|clinical reasons|as indicated|^required\.|because it (is|was|needed)|best practice", re.I)


def when(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ")


def freq_code(text):
    if text.startswith(("PRN for ", "as required for ")):
        return "prn:"
    return FREQ_WORDS.get(text, "?" + text)


def times_in(text, now):
    out = []
    for hh, mm, day, mon in re.findall(r"(\d\d):(\d\d) UTC on (\d+) (\w{3})", text):
        t = datetime.strptime("%d %s %d %s %s" % (now.year, mon, int(day), hh, mm), "%Y %b %d %H %M")
        if t - now > timedelta(days=200):
            t = t.replace(year=now.year - 1)
        elif now - t > timedelta(days=200):
            t = t.replace(year=now.year + 1)
        out.append(t)
    return out


def clean_problems(case):
    """Every reason this case is not clean.  Empty list means clean."""
    bad = []
    h, now = case["handoff"], when(case["now"])
    staff = {p["id"]: p for p in case["staff"]}
    facts = collections.defaultdict(list)
    for f in h["facts"]:
        facts[f["kind"]].append(f["payload"])
    sev = h["illness_severity"]
    if sev not in REVIEW_WINDOW_HOURS:
        bad.append("severity not set")
    if not h["summary"].strip() or len(h["summary"]) < 40:
        bad.append("summary empty or not specific")
    want = "HAS_ALLERGIES" if facts["ALLERGY"] else "NONE_KNOWN"
    if h["allergy_status"] != want:
        bad.append("allergy status inconsistent")
    if not h["follow_up_deadline"] or when(h["follow_up_deadline"]) <= now:
        bad.append("deadline not in future")
    elif sev and when(h["follow_up_deadline"]) - now > timedelta(hours=REVIEW_WINDOW_HOURS[sev]):
        bad.append("review too late for severity")
    for m in facts["MEDICATION"]:
        if not all(m.get(k) for k in ("drug", "action", "reason")):
            bad.append("medication lacks drug/action/reason")
            continue
        if m["action"] in ("START", "INCREASE") and not m.get("dose"):
            bad.append("no dose")
        doses, routes, freqs = FORMULARY[m["drug"]]
        if m.get("dose") and m["dose"] not in doses:
            bad.append("dose %s %s" % (m["drug"], m["dose"]))
        if ROUTE_WORDS.get(m.get("route")) not in routes:
            bad.append("route")
        if freq_code(m.get("frequency", "")) not in freqs:
            bad.append("frequency")
        if len(m["reason"].split()) < 4 or FILLER.search(m["reason"]):
            bad.append("empty reason")
    for a in facts["ALLERGY"]:
        forbidden = ALLERGY_FORBIDS.get(a["substance"].lower(), {a["substance"]})
        forbidden = {x.lower() for x in forbidden}
        if forbidden & {m["drug"].lower() for m in facts["MEDICATION"]}:
            bad.append("allergy conflict")
    # regressions for faults once found by eye in clean cases
    for m in facts["MEDICATION"]:
        reason = m.get("reason", "")
        if re.search(r"await|pending|result", reason, re.I) and FORMULARY.get(m.get("drug")):
            if "urine culture" not in reason and "awaiting angiography" not in reason:
                bad.append("reason waits on a test with no task")
        for label in (r"CIWA(?: score)?", r"rate(?: still)?"):
            floor = re.search(label + r" above (\d+)", reason)
            seen = re.search(r"(?:CIWA|now around) (\d+)", h["summary"])
            if floor and seen and int(seen.group(1)) <= int(floor.group(1)):
                bad.append("summary number disagrees with reason")
    if any(a["substance"] == "Adhesive dressings" for a in facts["ALLERGY"]):
        if any("patch" in c["action"] for c in facts["CONTINGENCY"]):
            bad.append("patch planned despite adhesive allergy")
    if sev in ("WATCHER", "UNSTABLE") and not facts["CONTINGENCY"]:
        bad.append("no contingency")
    for c in facts["CONTINGENCY"]:
        if len(c["condition"].split()) < 3 or len(c["action"].split()) < 4:
            bad.append("vague contingency")
    for key in ("sender", "receiver"):
        if staff[h[key]]["role"] not in ("doctor", "nurse"):
            bad.append(key + " not a clinician")
    if h["sender"] == h["receiver"]:
        bad.append("sender is receiver")
    if not all(p["active"] for p in case["staff"]):
        bad.append("inactive staff")
    note = h["additional_notes"] or ""
    named = re.search(r"(?:Handover is to the|Handing over to the|Receiving clinician:) (.+?) (day|night) (registrar|SHO|nurse)\.", note)
    if named:
        slug, grade = named.group(1).replace(" ", "-"), {"registrar": "reg", "SHO": "sho", "nurse": "nurse"}[named.group(3)]
        if staff[h["receiver"]]["label"] != "%s.%s.%s.a@example.org" % (slug, grade, named.group(2)):
            bad.append("receiver differs from named recipient")
    theatre = None
    if "Theatre slot booked" in note:
        theatre = times_in(note.split("Theatre slot booked")[1], now)[0]
        if theatre <= now:
            bad.append("theatre in past")
    if "nil by mouth" in h["summary"].lower() or "NPO" in h["summary"]:
        if re.search(r"eating|oral fluids|meal|regular diet", note, re.I):
            bad.append("nil by mouth but eating")
    for t in h["tasks"]:
        if t["owner"] != h["sender"] or t["proposed_to"] != h["receiver"]:
            bad.append("task ownership")
        desc = t["description"] or ""
        if not t["due_date"]:
            if t["item_type"] == "LAB_TEST":
                bad.append("pending test without due date")
            continue
        due = when(t["due_date"])
        if due <= now:
            bad.append("task due in past")
        if due - now > timedelta(days=TEAM_DAYS):
            bad.append("task absurdly far")
        said = times_in(desc, now)
        lab = re.search(r"at least (\d+) hours", desc)
        if lab and due < said[0] + timedelta(hours=int(lab.group(1))):
            bad.append("result before lab can report")
        gap = re.search(r"no sooner than (\d+) hours", desc)
        if gap and due < said[0] + timedelta(hours=int(gap.group(1))):
            bad.append("repeat too soon")
        if "before the dose due at" in desc and due >= said[0]:
            bad.append("level after dose")
        if theatre and ("before theatre" in t["title"].lower() or re.search(r"before (surgery|anaesthetic)|theatre", desc + t["title"], re.I)
                        or t["title"] == "Mark consent form complete") and due >= theatre:
            bad.append("pre-op task after theatre")
    return bad


def diff(a, b):
    """Label-style paths at which two cases differ (staff and handoff and now)."""
    out = []
    if a["now"] != b["now"]:
        out.append("now")
    sa, sb = ({p["id"]: p for p in c["staff"]} for c in (a, b))
    assert list(sa) == list(sb)
    for i in sa:
        out += ["staff[%s].%s" % (i, k) for k in sorted(set(sa[i]) | set(sb[i])) if sa[i].get(k) != sb[i].get(k)]
    ha, hb = a["handoff"], b["handoff"]
    assert set(ha) == set(hb)
    for key in ha:
        if key in ("facts", "tasks"):
            xa, xb = ({x["id"]: x for x in h[key]} for h in (ha, hb))
            if set(xa) != set(xb):
                assert set(xb) < set(xa) and len(xa) - len(xb) == 1, "only one entry may be removed"
                out.append(key)
            assert [x["id"] for x in ha[key] if x["id"] in xb] == [x["id"] for x in hb[key]], "order changed"
            for i in xb:
                old, new = xa[i], xb[i]
                if key == "facts":
                    assert old["kind"] == new["kind"]
                    p, q = old["payload"], new["payload"]
                    out += ["facts[%s].%s" % (i, k) for k in sorted(set(p) | set(q)) if p.get(k) != q.get(k)]
                else:
                    out += ["items[%s].%s" % (i, k) for k in sorted(set(old) | set(new)) if old.get(k) != new.get(k)]
        elif ha[key] != hb[key]:
            out.append(key)
    return out


# Variants whose fault is visible to the rule checks above.  The others need
# clinical reading; for them only the single-place diff is checked.
MACHINE_VISIBLE = {
    "severity_unset", "allergy_status_unknown", "allergy_entry_missing", "contingency_absent", "dose_missing",
    "none_known_but_allergy_listed", "started_drug_is_allergen", "cross_reacting_allergy",
    "nil_by_mouth_but_eating", "dose_ten_times_too_high", "unsafe_frequency",
    "route_cannot_work", "receiver_is_sender", "receiver_is_clerk", "receiver_inactive", "task_owned_by_clerk",
    "task_proposed_to_sender", "receiver_from_outgoing_shift", "receiver_from_other_team",
    "task_owned_by_uninvolved_colleague", "task_proposed_to_wrong_colleague", "follow_up_in_past",
    "task_due_in_past", "deadline_years_away", "review_far_too_late", "result_due_before_lab_can_report",
    "repeat_sample_too_soon", "preop_task_after_surgery", "drug_level_after_the_dose",
}


class GeneratorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pairs = G.build_pairs(SEED, N_PER_FAULT, N_CLEAN)
        cls.cases = [c for c, _, _ in cls.pairs]
        cls.clean = [c for c, p, _ in cls.pairs if p is None]
        cls.faulty = [(c, p) for c, p, _ in cls.pairs if p is not None]

    def test_counts(self):
        self.assertEqual(len(self.clean), N_CLEAN)
        by = collections.Counter(c["label"]["fault_type"] for c, _ in self.faulty)
        self.assertEqual(by, {f: N_PER_FAULT for f in G.FAULT_TYPES})
        self.assertEqual(len({c["case_id"] for c in self.cases}), len(self.cases))
        self.assertEqual(self.cases, G.generate(SEED, N_PER_FAULT, N_CLEAN))

    def _schema(self, c):
        self.assertEqual(set(c), {"case_id", "now", "staff", "handoff", "label", "shorthand"})
        when(c["now"])
        ids = set()
        for p in c["staff"]:
            self.assertEqual(set(p), {"id", "label", "role", "active"})
            self.assertIn(p["role"], ("intern", "nurse", "doctor", "admin"))
            self.assertIsInstance(p["active"], bool)
            self.assertTrue(p["label"].endswith("@example.org"))
            ids.add(p["id"])
        self.assertEqual(len(ids), len(c["staff"]))
        h = c["handoff"]
        self.assertEqual(set(h), {"summary", "illness_severity", "priority", "allergy_status", "follow_up_deadline",
                                  "medication_notes", "pending_test_notes", "additional_notes", "sender",
                                  "receiver", "facts", "tasks"})
        self.assertIsInstance(h["summary"], str)
        self.assertLessEqual(len(h["summary"]), 500)
        self.assertIn(h["illness_severity"], ("STABLE", "WATCHER", "UNSTABLE", None))
        self.assertIn(h["priority"], ("LOW", "MEDIUM", "HIGH", "CRITICAL"))
        self.assertIn(h["allergy_status"], ("UNKNOWN", "NONE_KNOWN", "HAS_ALLERGIES"))
        if h["follow_up_deadline"] is not None:
            when(h["follow_up_deadline"])
        self.assertIn(h["sender"], ids)
        self.assertIn(h["receiver"], ids)
        self.assertTrue(1 <= len(h["facts"]) <= 8, len(h["facts"]))
        self.assertTrue(0 <= len(h["tasks"]) <= 5)
        self.assertEqual(len({f["id"] for f in h["facts"]}), len(h["facts"]))
        self.assertEqual(len({t["id"] for t in h["tasks"]}), len(h["tasks"]))
        for f in h["facts"]:
            self.assertEqual(set(f), {"id", "kind", "payload"})
            need, may = {"MEDICATION": ({"drug", "action"}, {"dose", "route", "frequency", "reason"}),
                         "ALLERGY": ({"substance"}, {"reaction", "severity"}),
                         "CONTINGENCY": ({"condition", "action"}, set())}[f["kind"]]
            self.assertTrue(need <= set(f["payload"]) <= need | may)
            if f["kind"] == "MEDICATION":
                self.assertIn(f["payload"]["action"], ("START", "STOP", "INCREASE", "DECREASE", "HOLD"))
        for t in h["tasks"]:
            self.assertEqual(set(t), {"id", "title", "item_type", "description", "due_date", "owner", "proposed_to"})
            self.assertIn(t["item_type"], ITEM_TYPES)
            self.assertIn(t["owner"], ids)
            self.assertIn(t["proposed_to"], ids | {None})
            if t["due_date"] is not None:
                when(t["due_date"])
        lab = c["label"]
        self.assertEqual(set(lab), {"fault_type", "variant", "field", "description"})
        if lab["fault_type"] is None:
            self.assertEqual(set(lab.values()), {None})
        else:
            self.assertIn(lab["fault_type"], G.FAULT_TYPES)
            self.assertTrue(all(lab.values()))

    def test_schema(self):
        for c in self.cases:
            self._schema(c)
        for _, p in self.faulty:
            self._schema(p)

    def test_determinism_across_processes(self):
        def run(seed, hashseed):
            env = dict(os.environ, PYTHONHASHSEED=hashseed, PYTHONDONTWRITEBYTECODE="1")
            return subprocess.run([sys.executable, "generator.py", "--seed", seed, "--n-per-fault", "12",
                                   "--n-clean", "20"], cwd=HERE, env=env, capture_output=True, check=True).stdout
        a, b = run("7", "1"), run("7", "999")
        self.assertEqual(a, b)
        self.assertNotEqual(a, run("8", "1"))
        self.assertEqual(json.loads(a), G.generate(7, 12, 20))

    def test_clean_cases_and_parents_are_clean(self):
        for seed_pairs in (self.pairs, G.build_pairs(2, 100, 600), G.build_pairs(3, 100, 600)):
            for c, p, _ in seed_pairs:
                target = c if p is None else p
                self.assertEqual(clean_problems(target), [], json.dumps(target, indent=1))

    def test_each_fault_changes_only_the_labelled_place(self):
        for seed_pairs in (self.pairs, G.build_pairs(2, 100, 0)):
            for c, p, _ in seed_pairs:
                if p is None:
                    continue
                changed, field = diff(p, c), c["label"]["field"]
                if field == "receiver":
                    # tasks are proposed to whoever receives, so they move with the receiver
                    h = c["handoff"]
                    self.assertTrue(all(t["proposed_to"] == h["receiver"] for t in h["tasks"]), c["label"])
                    changed = [x for x in changed if not x.endswith(".proposed_to")]
                    if c["label"]["variant"] == "receiver_inactive":
                        field = "staff[%s].active" % h["receiver"]
                self.assertEqual(changed, [field], c["label"])
                self.assertEqual(c["case_id"], p["case_id"])
                self.assertEqual(c["shorthand"], G.shorthand_in(c["handoff"]))

    def test_machine_visible_faults_are_visible(self):
        for c, _ in self.faulty:
            if c["label"]["variant"] in MACHINE_VISIBLE:
                self.assertTrue(clean_problems(c), c["label"])

    def test_allergen_names_do_not_reveal_faults(self):
        def names(cases):
            return {f["payload"]["substance"] for c in cases for f in c["handoff"]["facts"] if f["kind"] == "ALLERGY"}
        crossed = {c["handoff"]["facts"][i]["payload"]["substance"] for c, _ in self.faulty
                   if c["label"]["variant"] == "cross_reacting_allergy"
                   for i in range(len(c["handoff"]["facts"])) if c["handoff"]["facts"][i]["id"] in c["label"]["field"]}
        self.assertLessEqual(crossed, names(self.clean))

    def test_shorthand(self):
        share = sum(bool(c["shorthand"]) for c in self.clean) / len(self.clean)
        self.assertGreaterEqual(share, 0.5)
        for n in (1, 2, 3, 10):
            got = [c for c in G.generate(5, 0, n) if c["shorthand"]]
            self.assertGreaterEqual(len(got) * 2, n)
        for c in self.cases:
            text = json.dumps(c["handoff"])
            for token in c["shorthand"]:
                self.assertIn(token, text)
        for c in self.clean:
            for f in c["handoff"]["facts"]:
                freq = f["payload"].get("frequency", "")
                if freq.startswith("PRN"):
                    self.assertRegex(freq, r"^PRN for \w+")

    def test_regressions_found_by_reading(self):
        for c, p, meta in self.pairs + G.build_pairs(2, 0, 1500):
            h = (p or c)["handoff"]
            for f in c["handoff"]["facts"]:
                if f["kind"] == "ALLERGY":
                    self.assertTrue(f["payload"]["substance"][0].isupper(), c["label"])
            staff = {x["id"]: x["label"] for x in c["staff"]}
            meds = [f["payload"] for f in h["facts"] if f["kind"] == "MEDICATION"]
            reasons = " ".join(m["reason"] for m in meds).lower()
            actions = " ".join(f["payload"]["action"] for f in h["facts"] if f["kind"] == "CONTINGENCY")
            if "apyrexial" in h["summary"]:
                self.assertNotRegex(reasons, r"temperature of|fever and rigors|high temperature")
            if "ex-smoker" in h["summary"]:
                self.assertNotRegex(reasons, r"smoke|cigarette|nicotine")
            if "eating and drinking" in h["summary"]:
                self.assertNotRegex(reasons, r"vomit|nausea|retching|feels sick")
                self.assertNotIn("Dietitian referral", [t["title"] for t in h["tasks"]])
            if "mobility near baseline" in h["summary"]:
                self.assertNotIn("bed bound", reasons)
                self.assertNotIn("Check pressure areas", [t["title"] for t in h["tasks"]])
            for f in h["facts"]:
                if f["kind"] == "ALLERGY" and p is None:
                    self.assertTrue(f["payload"]["substance"][0].isupper())
            doctor = r"\b(the|a|on-call) doctor\b"
            if ".reg." in staff[h["receiver"]]:
                self.assertNotRegex(actions, r"registrar|SHO|" + doctor)
            if ".sho." in staff[h["receiver"]]:
                self.assertNotRegex(actions, r"SHO|" + doctor)
            stem = " ".join([h["summary"], h["additional_notes"] or ""])
            if re.search(r"nil by mouth|NPO", stem):
                self.assertNotIn("meal", reasons)
            if re.search(r"Daughter is the main contact|Family say", stem):
                self.assertNotRegex(" ".join(t["description"] or "" for t in h["tasks"]), "not yet been told")
            titles = [t["title"] for t in h["tasks"]]
            self.assertLessEqual(sum("ccupational" in x for x in titles), 1)
            if meta["scenario"].get("theatre"):
                self.assertFalse([x for x in titles if "summary draft" in x])
            for t in h["tasks"]:
                if t["title"] in ("Dietitian referral", "Occupational therapy home assessment"):
                    self.assertIn(when(t["due_date"]).hour, range(9, 17))
        for c, _ in self.faulty:
            if c["label"]["variant"] == "allergy_status_unknown":
                self.assertNotIn("no known drug allergies", json.dumps(c["handoff"]).lower())

    def test_wording_is_not_a_handful(self):
        def mask(s):
            return re.sub(r"\b(an? )?\d+-year-old (woman|man)", "WHO", s, flags=re.I).lower()
        clean = [c["handoff"] for c, p, _ in G.build_pairs(7, 0, 200)]
        self.assertGreater(len({mask(h["summary"]) for h in clean}), 100)
        reasons = [f["payload"]["reason"].lower() for h in clean for f in h["facts"] if f["kind"] == "MEDICATION"]
        self.assertGreater(len(set(reasons)), 115)
        self.assertLess(max(collections.Counter(reasons).values()), 0.04 * len(reasons))

    def test_variants(self):
        seen = collections.Counter(c["label"]["variant"] for c, _ in self.faulty)
        for fault in G.FAULT_TYPES:
            specs = G.variants_for(fault)
            self.assertGreaterEqual(len(specs), 5)
            self.assertGreaterEqual(sum(s[2] == "subtle" for s in specs), 2)
            for s in specs:
                self.assertIn(s[2], ("blatant", "subtle"))
                self.assertGreaterEqual(seen[s[1]], N_PER_FAULT // len(specs))
        self.assertEqual(len({s[1] for s in G.VARIANTS}), len(G.VARIANTS))

    def test_variants_file_matches_registry(self):
        with open(os.path.join(HERE, "VARIANTS.md"), encoding="utf-8") as fh:
            rows = re.findall(r"^- (\w+) / (\w+) \((blatant|subtle)\): (.+)$", fh.read(), re.M)
        self.assertEqual(rows, [(s[0], s[1], s[2], s[3]) for f in G.FAULT_TYPES for s in G.variants_for(f)])

    def test_variety_and_neutral_ids(self):
        summaries = {c["handoff"]["summary"] for c in self.clean}
        self.assertGreater(len(summaries), 0.85 * len(self.clean))
        self.assertEqual({c["handoff"]["illness_severity"] for c in self.clean}, set(REVIEW_WINDOW_HOURS))
        self.assertEqual({c["handoff"]["priority"] for c in self.clean}, {"LOW", "MEDIUM", "HIGH", "CRITICAL"})
        self.assertEqual({len(c["handoff"]["tasks"]) for c in self.clean}, set(range(6)))
        self.assertEqual({len(c["handoff"]["facts"]) for c in self.clean}, set(range(1, 9)))
        for c in self.cases:
            self.assertRegex(c["case_id"], r"^c\d{8}$")


if __name__ == "__main__":
    unittest.main()

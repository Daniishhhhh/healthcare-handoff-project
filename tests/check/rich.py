"""Long, realistic-looking synthetic handoffs, to show that the pools do not run out."""

from datetime import datetime

from app.domain.types import FactView, HandoffView, TaskView

_DUE = datetime(2026, 12, 25, 14, 0)
_STAFF = ("dr.b@example.test", "nurse.c@example.test", "nurse.d@example.test")


def _view(summary, notes, facts, tests):
    return HandoffView(
        id="rich", summary=summary, additional_notes=notes, priority="HIGH",
        illness_severity="UNSTABLE", allergy_status="HAS_ALLERGIES", follow_up_deadline=_DUE,
        facts=tuple(FactView(f"f{i}", kind, body) for i, (kind, body) in enumerate(facts)),
        tasks=tuple(TaskView(id=f"t{i}", title=title, item_type="LAB_TEST", due_date=_DUE,
                             owner_label="dr.a@example.test") for i, title in enumerate(tests)),
        staff_labels=_STAFF)


def _med(drug, action, dose, reason):
    return "MEDICATION", {"drug": drug, "action": action, "dose": dose, "route": "oral",
                          "frequency": "twice daily", "reason": reason}


RICH = (
    _view(
        "Synthetic. 71 year old admitted two days ago with community acquired pneumonia and "
        "new confusion. On 2 litres oxygen, saturation 93 percent, BP 104/62, heart rate 108, "
        "temperature 38.1. Blood glucose has been high on the ward. Urine output is borderline "
        "and the team want a fluid review overnight. No chest pain at present but had some on "
        "admission, ECG showed sinus tachycardia. Pain score 3. Family have been updated and "
        "would like a call if there is any change. Please review observations every hour and "
        "escalate to the registrar if the patient looks worse.",
        "Keep nil by mouth until the swallow assessment. Catheter in place since this morning.",
        [("ALLERGY", {"substance": "Penicillin", "reaction": "Rash", "severity": "MODERATE"}),
         _med("Doxycycline", "START", "100 mg", "pneumonia"),
         _med("Metformin", "HOLD", "500 mg", "acute kidney injury"),
         _med("Furosemide", "STOP", "40 mg", "low blood pressure"),
         _med("Enoxaparin", "START", "40 mg", "clot prevention"),
         ("CONTINGENCY", {"condition": "oxygen need rises above 4 litres",
                          "action": "repeat the blood gas and call the registrar"}),
         ("CONTINGENCY", {"condition": "systolic BP falls under 90",
                          "action": "give a 250 ml fluid bolus and reassess"})],
        ["Repeat renal function", "Sputum culture result"]),
    _view(
        "Synthetic. Day one after emergency laparotomy. Drain in the right flank with serous "
        "output, wound dressing dry. Epidural running, pain score 5 on movement. Passing small "
        "amounts of urine via catheter, lactate was raised in theatre and is now falling. Has "
        "vomited once, antiemetic given. Mobilise with physiotherapy tomorrow. Diabetic on "
        "insulin with glucose checks four hourly. Mild calf tenderness noted on the left, "
        "to be looked at again in the morning. Haemoglobin dropped slightly after surgery and "
        "the surgical team are aware. New chest signs at the right base, watch for fever.",
        "Sips of water only. Next of kin is visiting in the evening.",
        [("ALLERGY", {"substance": "Latex", "reaction": "Hives"}),
         _med("Ceftriaxone", "START", "2 g", "intra-abdominal cover"),
         _med("Morphine", "DECREASE", "5 mg", "drowsiness"),
         _med("Ramipril", "HOLD", "5 mg", "low pressure after surgery"),
         _med("Ondansetron", "START", "4 mg", "vomiting"),
         ("CONTINGENCY", {"condition": "drain output becomes bloody",
                          "action": "page the surgical team and crossmatch blood"}),
         ("CONTINGENCY", {"condition": "temperature above 38 degrees",
                          "action": "send blood cultures and a chest X-ray"})],
        ["Haemoglobin recheck", "Magnesium level"]),
    _view(
        "Synthetic. Known heart failure admitted with breathlessness and leg swelling. Weight "
        "down 2 kg since yesterday on intravenous diuretics. Potassium was low this morning and "
        "has been replaced. Atrial fibrillation with heart rate around 95. Had a fall at home "
        "last week, CT head was normal. Some new confusion overnight which settled. Fluid "
        "restriction of 1.5 litres. Daily weights and strict input and output chart. Call the "
        "cardiology team if chest pain returns or the rate stays above 120. Oxygen weaned off "
        "this afternoon and saturations are stable on air. Seizure history, none this year.",
        "Hearing aid is in the bedside drawer.",
        [("ALLERGY", {"substance": "Ibuprofen", "reaction": "Wheeze", "severity": "SEVERE"}),
         _med("Bisoprolol", "INCREASE", "5 mg", "rate control"),
         _med("Apixaban", "START", "5 mg", "stroke prevention"),
         _med("Spironolactone", "START", "25 mg", "heart failure"),
         _med("Digoxin", "STOP", "125 mcg", "high level"),
         ("CONTINGENCY", {"condition": "urine output below 30 ml per hour",
                          "action": "call the medical registrar and review fluids"}),
         ("CONTINGENCY", {"condition": "new chest pain",
                          "action": "record a 12-lead ECG and give oxygen"})],
        ["Potassium recheck", "Digoxin level"]),
)

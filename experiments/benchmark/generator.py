"""Synthetic clinical handoff generator (standard library only, no network, no LLM).

    generate(seed, n_per_fault, n_clean) -> list[dict]
    python generator.py --seed 1 --n-per-fault 5 --n-clean 10 > cases.json

Every faulty case is a clean case with exactly one mutation.  build_pairs() also
returns the clean parent of each case, for testing.
"""
from __future__ import annotations

import argparse
import copy
import json
import random
import re
import sys
from datetime import datetime, timedelta

FAULT_TYPES = ("missing_fact", "contradiction", "wrong_owner",
               "impossible_deadline", "padded_rationale", "unclear_instruction")

SHORTHAND = ("PRN", "STAT", "NPO", "q4h", "q6h", "q8h", "q12h", "BD", "TDS", "QDS",
             "IV", "PO", "SC", "PR", "SOB", "NKDA", "d/c", "w/", "o/n")

_EXPAND = (("d/c", "discharge"), ("w/", "with"), ("o/n", "overnight"), ("SOB", "short of breath"),
           ("NPO", "nil by mouth"), ("IV", "intravenous"), ("PO", "oral"), ("STAT", "immediately"),
           ("NKDA", "no known drug allergies"))


def _token_re(token):
    return re.compile(r"(?<![A-Za-z0-9/])" + re.escape(token) + r"(?![A-Za-z0-9/])")


_TOKEN_RES = [(t, _token_re(t)) for t in SHORTHAND]
_EXPAND_RES = [(_token_re(a), b) for a, b in _EXPAND]

# --------------------------------------------------------------------------
# Clinical scenarios.  All text is written WITH shorthand; the plain rendering
# expands it.  Each scenario is internally coherent: its drugs, tests and
# plans belong together, so random sampling cannot pair unrelated things.
# --------------------------------------------------------------------------

def M(drug, action, dose, route, freq, reason, **kw):
    return dict(drug=drug, action=action, dose=dose, route=route, freq=freq, reason=reason, **kw)


def C(cond, act, soft_cond, soft_act, ref_act):
    """Contingency: precise condition/action plus three degraded wordings."""
    return dict(condition=cond, action=act, soft_condition=soft_cond,
                soft_action=soft_act, ref_action=ref_act)


def T(title, item_type, desc, lo=2, hi=12, **kw):
    return dict(title=title, item_type=item_type, desc=desc, lo=lo, hi=hi, **kw)


def S(key, team, severity, sex, ages, summaries, meds, conts, tasks, extras=(), **kw):
    return dict(key=key, team=team, severity=severity, sex=sex, ages=ages, summaries=summaries,
                meds=meds, conts=conts, tasks=tasks, extras=list(extras), **kw)


ORAL_EXTRAS = ("paracetamol", "omeprazole", "senna", "ondansetron", "enoxaparin", "nicotine")
NBM_EXTRAS = ("paracetamol_iv", "ondansetron", "enoxaparin", "nicotine")

SCENARIOS = [
 S("cap", "respiratory", "WATCHER", "any", (48, 88),
   ["{Who} admitted w/ right lower lobe pneumonia (CURB-65 2). Still needs 2 L oxygen to hold SpO2 94%; SOB on minimal exertion.",
    "Community-acquired pneumonia in a {who}. Febrile on arrival, now 37.9, on IV antibiotics and 2 L nasal oxygen. Watch the oxygen requirement o/n.",
    "{Who}. Day 1 of treatment for chest infection w/ right basal consolidation on film. Oxygen 2 L, RR 22, eating a little."],
   [M("co-amoxiclav", "START", "1.2 g", "iv", "tds", "right lower lobe consolidation with fever and raised CRP"),
    M("clarithromycin", "START", "500 mg", "po", "bd", "atypical cover for community-acquired pneumonia needing oxygen")],
   [C("SpO2 stays below 92% on 2 L", "increase oxygen to target 94-98%, take an ABG and call the medical registrar",
      "the breathing gets worse", "increase the oxygen by a suitable amount and get help", "turn it up and repeat it"),
    C("temperature goes above 38.5 C", "repeat blood cultures and review the antibiotic choice",
      "the temperature is a worry", "send the usual samples", "send it again")],
   [T("Chase final blood culture report", "LAB_TEST", None, kind="culture", turnaround=48, sent=(6, 20),
      stmt="Blood cultures from admission are still pending."),
    T("Repeat CRP and U&E", "LAB_TEST", "Confirms the response to antibiotics and checks kidney function.", 10, 20, bare=True),
    T("Sputum sample for culture", "LAB_TEST", "A productive cough has started and no sputum has been sent yet.", 3, 12)],
   ("paracetamol", "omeprazole", "senna", "enoxaparin", "nicotine")),

 S("copd", "respiratory", "WATCHER", "any", (58, 86),
   ["{Who} w/ infective exacerbation of COPD. CO2 retainer: target SpO2 88-92%. Less SOB after nebulisers but still using accessory muscles.",
    "Admitted this shift: {who}, COPD flare w/ green sputum and wheeze. Known retainer, keep sats 88-92%.",
    "{Who}, COPD (ex-smoker), exacerbation. Gas on arrival pH 7.36, pCO2 7.1; venturi 28% in progress."],
   [M("prednisolone", "START", "30 mg", "po", "od", "5-day course for wheeze and increased breathlessness"),
    M("salbutamol", "START", "5 mg", "neb", "q4h", "widespread expiratory wheeze on auscultation"),
    M("doxycycline", "START", "100 mg", "po", "od", "purulent sputum suggesting bacterial exacerbation", tags=("tetracycline",))],
   [C("repeat gas shows pH below 7.35 with a rising pCO2", "start NIV and call the respiratory registrar",
      "the gas looks bad", "consider other breathing support", "start that and tell them"),
    C("SpO2 rises above 92%", "turn the inspired oxygen down and recheck saturations in 30 minutes",
      "the sats are not where they should be", "adjust the oxygen as appropriate", "lower it to the other one")],
   [T("Repeat arterial blood gas", "LAB_TEST", "First gas taken at {t0}; repeat no sooner than {k} hours afterwards to check CO2 retention.", kind="timed", k=2, always=True,
      stmt="Repeat blood gas still to be done."),
    T("Inhaler technique review", "CONSULTATION", "Third admission this year; technique has never been checked.", 12, 30, bare=True)],
   ORAL_EXTRAS[:5]),

 S("pe", "respiratory", "WATCHER", "any", (30, 75),
   ["{Who} w/ confirmed segmental PE on CTPA after two days of pleuritic pain and breathlessness. Haemodynamically stable so far, HR 104.",
    "Pulmonary embolism, {who}. Started anticoagulation this shift; comfortable at rest, sats 95% on air.",
    "{Who}, recent long-haul flight, now segmental PE. HR 100-110, BP 118/74. Needs close obs for the first 24 hours."],
   [M("apixaban", "START", "10 mg", "po", "bd", "segmental PE on CTPA; loading dose for the first 7 days", tags=("anticoag",),
      stmt="Apixaban loading has started.", anti="Anticoagulation is being withheld for now.")],
   [C("systolic BP drops below 90 or HR rises above 120", "call the medical registrar immediately for urgent echo and thrombolysis decision",
      "obs deteriorate", "escalate in the usual way if felt necessary", "call them about doing the other thing"),
    C("there is any haemoptysis or other major bleeding", "stop apixaban, send FBC and coagulation and call the registrar",
      "there is some bleeding", "manage the bleeding appropriately", "stop it and check")],
   [T("Bedside echocardiogram", "OTHER", "Looking for right heart strain, which would change the escalation plan.", 3, 14, urgent=True),
    T("Repeat FBC", "LAB_TEST", "Baseline platelets were borderline at the start of anticoagulation.", 10, 22, bare=True, stmt="A repeat FBC is outstanding.")],
   ("paracetamol", "omeprazole", "senna", "ondansetron", "nicotine")),

 S("nstemi", "cardiology", "WATCHER", "any", (50, 84),
   ["{Who} w/ NSTEMI: central chest pain at rest, lateral ST depression, first troponin raised. Pain free since GTN.",
    "Chest pain admission. {Who}, troponin positive, for angiography on the next list. Currently comfortable, telemetry on.",
    "{Who}. Acute coronary syndrome (NSTEMI) on a background of hypertension. No pain for two hours; monitor in place."],
   [M("aspirin", "START", "75 mg", "po", "od", "antiplatelet cover for NSTEMI awaiting angiography", tags=("nsaid",)),
    M("ticagrelor", "START", "90 mg", "po", "bd", "second antiplatelet agent for acute coronary syndrome"),
    M("atorvastatin", "START", "80 mg", "po", "on", "secondary prevention after acute coronary syndrome"),
    M("fondaparinux", "START", "2.5 mg", "sc", "od", "anticoagulation for NSTEMI until angiography", tags=("anticoag",))],
   [C("chest pain recurs and lasts more than 10 minutes despite GTN", "repeat a 12-lead ECG and call the cardiology registrar",
      "the pain is concerning", "treat the pain as needed", "do another one and ring them"),
    C("telemetry shows sustained VT or new heart block", "attach defibrillator pads and put out a medical emergency call",
      "the rhythm looks odd", "keep an eye on it and act accordingly", "put them on and call")],
   [T("Repeat troponin", "LAB_TEST", "First sample taken at {t0}; repeat no sooner than {k} hours afterwards to show the rise or fall.", kind="timed", k=3, always=True,
      stmt="Second troponin not yet taken."),
    T("Confirm slot on angiography list", "FOLLOW_UP", "Needs to go to the catheter lab within 72 hours of the event.", 10, 24, always=True)],
   ("paracetamol", "omeprazole", "senna", "ondansetron", "nicotine")),

 S("af", "cardiology", "WATCHER", "any", (60, 90),
   ["{Who} w/ new atrial fibrillation, rate 120-135 on arrival, now around 105. Mild breathlessness, BP holding.",
    "Fast AF in a {who}, likely triggered by a recent viral illness. Rate slowly settling; BP 112/70.",
    "{Who}. Palpitations for 3 days, ECG shows AF. Anticoagulation discussed and agreed."],
   [M("bisoprolol", "INCREASE", "5 mg", "po", "od", "ventricular rate still fast on the previous 2.5 mg"),
    M("apixaban", "START", "5 mg", "po", "bd", "stroke prevention, CHA2DS2-VASc score 4", tags=("anticoag",),
      stmt="Apixaban started today.", anti="Not anticoagulated; decision deferred.")],
   [C("heart rate stays above 130 for 30 minutes", "give digoxin 500 micrograms IV and call the cardiology registrar",
      "the rate is fast", "give something for the rate", "give the other one and call"),
    C("systolic BP falls below 90 or there is chest pain", "call the medical emergency team for urgent cardioversion",
      "the patient seems unwell", "escalate if appropriate", "get them to do it")],
   [T("Thyroid function result", "LAB_TEST", "Hyperthyroidism must be excluded as the cause of new AF.", 5, 14, bare=True, stmt="TFTs sent and awaited."),
    T("Repeat 12-lead ECG", "MONITORING", "Documents rate and QT after the beta-blocker increase.", 3, 10, bare=True)],
   ORAL_EXTRAS[:4] + ("nicotine",)),

 S("hf", "cardiology", "WATCHER", "any", (66, 92),
   ["{Who} w/ decompensated heart failure: orthopnoea, oedema to thighs, weight up 6 kg. Diuresing on IV furosemide.",
    "Fluid overload in known HFrEF. {Who}, SOB lying flat, 1 L negative over the last 12 hours.",
    "{Who}. Heart failure exacerbation after missing tablets. Still crackles to mid zones; fluid balance chart running."],
   [M("furosemide", "INCREASE", "80 mg", "iv", "bd", "persistent pulmonary oedema despite 40 mg twice daily"),
    M("spironolactone", "HOLD", "25 mg", "po", "od", "potassium 5.7 on the latest bloods",
      stmt="Spironolactone is on hold.", anti="Spironolactone continues at the usual dose.")],
   [C("urine output is under 100 mL in the 2 hours after a dose", "bladder scan and call the registrar about a furosemide infusion",
      "urine output is disappointing", "give more diuretic as needed", "do the scan and give more of it"),
    C("SpO2 drops below 92% or RR rises above 28", "sit upright, start oxygen and call the medical registrar for CPAP review",
      "breathing is uncomfortable", "support as required", "start it and let them know")],
   [T("Repeat U&E", "LAB_TEST", "Potassium and creatinine need checking on high-dose diuretic.", 10, 18, kind="monitor", for_drug="furosemide", stmt="Next U&E still to be checked."),
    T("Daily weight", "MONITORING", "Weight is the most reliable guide to how much fluid has been removed.", 10, 20, bare=True, morning=True),
    T("Heart failure nurse referral", "CONSULTATION", "Second admission in three months with poor adherence.", 14, 40)],
   ("paracetamol", "senna", "enoxaparin", "nicotine")),

 S("aki", "renal", "WATCHER", "any", (60, 90),
   ["{Who} w/ acute kidney injury (creatinine 240, baseline 95) after 3 days of vomiting. Dry on examination, passing small volumes.",
    "Pre-renal AKI in a {who} w/ type 2 diabetes. Rehydrating; potassium 5.2 at last check.",
    "{Who}. AKI stage 2 from dehydration and gastroenteritis. Catheterised for hourly output."],
   [M("ramipril", "HOLD", "5 mg", "po", "od", "acute kidney injury with creatinine 240", stmt="Ramipril held.", anti="Continue ramipril as normal."),
    M("metformin", "HOLD", "1 g", "po", "bd", "risk of lactic acidosis while kidney function is impaired"),
    M("sodium chloride 0.9%", "START", "1 L", "iv", "q8h", "volume depletion with postural drop in blood pressure", tags=("fluid",))],
   [C("urine output is below 30 mL/h for 2 consecutive hours", "give a 250 mL sodium chloride bolus and call the registrar",
      "output drops off", "give some more fluid", "give another of those"),
    C("potassium is 6.0 or higher", "do an ECG, start the hyperkalaemia protocol and call the renal registrar",
      "the potassium is high", "treat as appropriate", "start it and ring")],
   [T("Repeat U&E", "LAB_TEST", "Tracks creatinine and potassium after fluid replacement.", 6, 14, kind="monitor", for_drug="sodium chloride 0.9%", stmt="Repeat renal bloods pending."),
    T("Renal tract ultrasound", "OTHER", "Obstruction has not yet been excluded.", 8, 30, bare=True)],
   ("paracetamol", "ondansetron", "nicotine", "omeprazole")),

 S("hyperk", "renal", "UNSTABLE", "any", (45, 85),
   ["{Who} on haemodialysis, missed two sessions. K+ 7.1 w/ peaked T waves and broad QRS. Treatment given STAT; dialysis team contacted.",
    "Severe hyperkalaemia (7.3) in a dialysis patient, {who}. ECG changes present, unstable, on continuous monitoring.",
    "{Who}, end-stage kidney disease, life-threatening potassium of 6.9 w/ bradycardia 44. Emergency treatment under way."],
   [M("calcium gluconate 10%", "START", "30 mL", "iv", "stat", "cardiac membrane protection for hyperkalaemic ECG changes", no_ten=True),
    M("soluble insulin", "START", "10 units", "iv", "stat", "shifts potassium into cells; given with 25 g glucose"),
    M("ramipril", "HOLD", "2.5 mg", "po", "od", "serum potassium is above 6.5", stmt="Ramipril stopped for now.", anti="Carry on with ramipril as before.")],
   [C("QRS widens further or the heart rate falls below 40", "repeat calcium gluconate 30 mL IV and put out a medical emergency call",
      "the ECG changes", "repeat treatment if indicated", "give it again"),
    C("potassium is still above 6.5 after treatment", "call the renal registrar for emergency dialysis",
      "potassium has not improved enough", "discuss further options", "ring them to do it")],
   [T("Repeat serum potassium", "LAB_TEST", "Sample before treatment taken at {t0}; repeat no sooner than {k} hours afterwards to catch rebound.", kind="timed", k=2, always=True,
      stmt="Post-treatment potassium awaited."),
    T("Hourly capillary glucose", "MONITORING", "Insulin was given, so hypoglycaemia can occur for several hours.", 1, 2, kind="monitor", for_drug="soluble insulin")],
   ()),

 S("ugib", "gastroenterology", "UNSTABLE", "any", (48, 86),
   ["{Who} w/ upper GI bleed: two large episodes of haematemesis, BP 88/54 on arrival, now 104/66 w/ transfusion. NPO for endoscopy.",
    "Haematemesis and melaena in a {who} on anticoagulation. Hb 72, tachycardic 124. NPO, second unit running.",
    "{Who}, bleeding peptic ulcer suspected. Haemodynamically labile. Keep NPO; endoscopist aware."],
   [M("apixaban", "HOLD", "5 mg", "po", "bd", "active upper GI bleeding", tags=("anticoag",), stmt="Apixaban is held.", anti="Apixaban to be given as usual tonight."),
    M("pantoprazole", "START", "80 mg", "iv", "stat", "suspected bleeding peptic ulcer before endoscopy")],
   [C("there is further haematemesis or systolic BP falls below 90", "activate the major haemorrhage protocol and call the gastro registrar",
      "there is more bleeding", "resuscitate as required", "start it and call them"),
    C("haemoglobin is below 70", "transfuse one unit of red cells and recheck Hb",
      "the Hb is low", "consider blood", "give another")],
   [T("Repeat haemoglobin", "LAB_TEST", "Sample taken at {t0}; repeat no sooner than {k} hours afterwards so the transfusion has equilibrated.", kind="timed", k=2, always=True,
      stmt="Post-transfusion Hb not back."),
    T("Group and save second sample", "LAB_TEST", "Blood bank needs a confirmed group before issuing more units.", 1, 3, bare=True),
    T("Confirm endoscopy time", "FOLLOW_UP", "Source control is needed; the endoscopist asked for a call once BP holds.", 2, 6)],
   (), npo=True),

 S("urosepsis", "acute medicine", "UNSTABLE", "any", (62, 93),
   ["{Who} w/ urosepsis: temp 39.2, BP 84/50, lactate 4.1. Two fluid boluses given, BP 94/58. Antibiotics started.",
    "Septic from a urinary source. {Who}, confused, hypotensive on arrival, responding partly to IV fluid.",
    "{Who}. Sepsis w/ positive urine dip and rigors. MAP hovering around 65; may need critical care."],
   [M("piperacillin-tazobactam", "START", "4.5 g", "iv", "q6h", "sepsis of urinary origin with hypotension"),
    M("Hartmann's solution", "START", "500 mL", "iv", "stat", "lactate 4.1 and systolic BP under 90", tags=("fluid",), no_ten=True),
    M("amlodipine", "HOLD", "10 mg", "po", "od", "hypotension due to sepsis", stmt="Amlodipine withheld.", anti="Amlodipine to continue as charted.")],
   [C("MAP remains below 65 after a further 500 mL bolus", "refer to critical care for vasopressors",
      "the blood pressure stays low", "consider escalation", "give it and then refer on if needed"),
    C("urine output is under 0.5 mL/kg/h over 2 hours", "call the medical registrar and reassess fluid status",
      "urine output is poor", "optimise fluids", "do more of the same")],
   [T("Chase final blood culture report", "LAB_TEST", None, kind="culture", turnaround=48, stmt="Blood and urine cultures pending.", always=True),
    T("Repeat lactate", "LAB_TEST", "First lactate taken at {t0}; repeat no sooner than {k} hours afterwards to judge clearance.", kind="timed", k=2, always=True,
      stmt="Repeat lactate outstanding.")],
   ("paracetamol_fever",)),

 S("mrsa", "infectious diseases", "WATCHER", "any", (35, 80),
   ["{Who} w/ MRSA bacteraemia from an infected cannula site. Afebrile for 12 hours, on IV vancomycin.",
    "MRSA in blood cultures: {who}. Line removed; needs levels and surveillance cultures.",
    "{Who}. Staphylococcus aureus (MRSA) bloodstream infection, day 2 of treatment. Murmur to be assessed."],
   [M("vancomycin", "START", "1 g", "iv", "bd", "MRSA bacteraemia confirmed on two culture bottles")],
   [C("temperature rises above 38 C or new back pain appears", "repeat two sets of blood cultures and call the infection registrar",
      "there are new symptoms", "investigate as needed", "send them again and ring"),
    C("urine output falls or creatinine rises by more than 25%", "omit the next vancomycin dose and discuss with pharmacy",
      "the kidneys look worse", "adjust the dosing", "skip it and ask")],
   [T("Vancomycin trough level", "LAB_TEST", "Level is taken just before the dose due at {tdose}; dosing depends on it.", kind="level", for_drug="vancomycin",
      stmt="Trough level not yet done."),
    T("Transthoracic echocardiogram", "OTHER", "Endocarditis must be excluded in S. aureus bacteraemia.", 14, 40, bare=True, always=True),
    T("Chase repeat blood culture report", "LAB_TEST", None, kind="culture", turnaround=48, sent=(3, 20), stmt="Surveillance cultures outstanding.", always=True)],
   ORAL_EXTRAS),

 S("pyelo", "urology", "STABLE", "female", (20, 60),
   ["{Who} w/ right pyelonephritis, improving. Apyrexial for the last 12 hours, tolerating PO fluids, mobile.",
    "Pyelonephritis, {who}. Flank pain much better, eating and drinking, likely d/c in 48 hours.",
    "{Who}. Kidney infection treated w/ once-daily IV gentamicin; obs normal all shift."],
   [M("gentamicin", "START", "360 mg", "iv", "od", "pyelonephritis with a resistant E. coli on the last urine culture")],
   [C("temperature goes above 38 C again", "send blood cultures and ask the urology registrar about imaging",
      "she seems worse", "look into it", "send those and ask")],
   [T("Gentamicin level before next dose", "LAB_TEST", "Level is taken just before the dose due at {tdose}; dosing depends on it.", kind="level", for_drug="gentamicin",
      stmt="Gentamicin level to be taken."),
    T("Chase urine culture sensitivities", "LAB_TEST", None, kind="culture", turnaround=36, sent=(14, 30), stmt="Urine culture sensitivities pending.")],
   ("paracetamol", "senna", "enoxaparin")),

 S("dka", "endocrinology", "UNSTABLE", "any", (18, 55),
   ["{Who} w/ type 1 diabetes in DKA: pH 7.12, ketones 5.8. Fixed-rate insulin running, still drowsy and dry.",
    "Diabetic ketoacidosis after missed insulin during a vomiting illness. {Who}, Kussmaul breathing on arrival, bicarbonate 9.",
    "{Who}, DKA, pH 7.18, still drowsy, HR 122. Second litre of saline in progress; ketones falling slowly."],
   [M("soluble insulin infusion", "START", "6 units/h", "iv", "inf", "ketones 5.8 with metabolic acidosis", tags=("insulin",)),
    M("sodium chloride 0.9% with potassium chloride 20 mmol", "START", "1 L", "iv", "q4h", "fluid deficit from osmotic diuresis and vomiting", tags=("fluid",))],
   [C("capillary glucose falls below 14 mmol/L", "start 10% glucose at 125 mL/h and keep the insulin running",
      "sugar comes down", "change the fluids as appropriate", "add the other bag"),
    C("potassium is below 3.5 mmol/L", "call the registrar and replace potassium through the protocol bag",
      "potassium is off", "correct as needed", "add some and call")],
   [T("Hourly ketones and glucose", "MONITORING", "The insulin rate is adjusted from the hourly fall in ketones.", 1, 2, kind="monitor", for_drug="soluble insulin infusion"),
    T("Repeat venous blood gas", "LAB_TEST", "First gas taken at {t0}; repeat no sooner than {k} hours afterwards to check acidosis and potassium.", kind="timed", k=2, always=True,
      stmt="Next venous gas outstanding.")],
   ("ondansetron", "enoxaparin")),

 S("t2dm", "endocrinology", "STABLE", "any", (40, 75),
   ["{Who} admitted w/ high glucose (19 mmol/L) and no ketones, new type 2 diabetes. Well, drinking freely.",
    "New diagnosis of type 2 diabetes in a {who}. Glucose 11-14 now; education started.",
    "{Who}. Type 2 diabetes picked up incidentally during admission for dizziness, which has resolved. Aim d/c once glucose plan agreed."],
   [M("metformin", "START", "500 mg", "po", "bd", "new type 2 diabetes with presenting glucose 19 mmol/L and normal kidney function"),
    M("atorvastatin", "START", "20 mg", "po", "on", "diabetes with 10-year cardiovascular risk of 18%")],
   [C("capillary glucose is above 20 mmol/L", "check blood ketones and call the medical SHO",
      "glucose is high", "manage accordingly", "check the other thing")],
   [T("HbA1c result", "LAB_TEST", "Guides the choice and intensity of treatment.", 20, 48, bare=True, stmt="HbA1c sent, result awaited."),
    T("Diabetes specialist nurse review", "CONSULTATION", "Needs meter teaching before going home.", 12, 30, bare=True)],
   ("paracetamol", "senna", "enoxaparin", "nicotine")),

 S("inr", "haematology", "WATCHER", "any", (65, 90),
   ["{Who} on warfarin for atrial fibrillation, INR 8.4 after a course of antibiotics. No active bleeding, small bruises.",
    "Raised INR (9.1) in a {who}. No bleeding seen; had a low-dose vitamin K.",
    "{Who}. Over-anticoagulated on warfarin, INR 8.7, gums oozed once earlier then stopped."],
   [M("warfarin", "HOLD", "3 mg", "po", "od", "INR above 8 carries a high risk of bleeding", tags=("anticoag",), stmt="Warfarin is withheld.", anti="Give the usual warfarin dose this evening."),
    M("phytomenadione (vitamin K)", "START", "1 mg", "po", "stat", "partial reversal of INR above 8 without major bleeding", no_ten=True)],
   [C("there is any significant bleeding or a head injury", "give prothrombin complex concentrate and call the haematology registrar",
      "there is bleeding of concern", "reverse as appropriate", "give it and ring"),
    C("INR is still above 8 tomorrow", "give a further 1 mg vitamin K PO",
      "the INR is still up", "repeat treatment as needed", "give the same again")],
   [T("Repeat INR", "LAB_TEST", "Decides whether more vitamin K is needed and when warfarin can restart.", 9, 16, kind="monitor", for_drug="warfarin",
      stmt="INR to be rechecked."),
    T("Anticoagulation clinic referral", "FOLLOW_UP", "Unstable INR control with three out-of-range results this quarter.", 14, 36, bare=True)],
   ("paracetamol", "senna")),

 S("neutsepsis", "oncology", "UNSTABLE", "any", (30, 74),
   ["{Who} day 9 after chemotherapy w/ neutropenic sepsis: neutrophils 0.2, temp 38.9, BP 92/55.",
    "Febrile neutropenia in a {who} receiving treatment for lymphoma. Hypotensive despite fluid; antibiotics given within the hour.",
    "{Who}, neutropenic and septic. Rigors, HR 128, BP 88/50. Side room, protective isolation."],
   [M("meropenem", "START", "1 g", "iv", "q8h", "febrile neutropenia with haemodynamic instability", tags=("carbapenem",)),
    M("filgrastim", "START", "300 micrograms", "sc", "od", "neutrophil count 0.2 with sepsis")],
   [C("systolic BP is below 90 after a 500 mL bolus", "refer to critical care and call the oncology consultant",
      "pressure stays low", "escalate appropriately", "give it then refer"),
    C("fever persists 48 hours after starting antibiotics", "discuss antifungal cover with microbiology",
      "still febrile after a while", "consider more cover", "add the other one")],
   [T("Chase final blood culture report", "LAB_TEST", None, kind="culture", turnaround=48, stmt="Peripheral and line cultures pending.", always=True),
    T("Repeat full blood count", "LAB_TEST", "Neutrophil recovery determines how long isolation and antibiotics continue.", 10, 22, bare=True)],
   ("paracetamol_fever", "ondansetron")),

 S("ra", "rheumatology", "STABLE", "any", (35, 78),
   ["{Who} w/ rheumatoid arthritis, admitted for a flare of hand and knee synovitis. Comfortable, independent.",
    "Rheumatoid flare in a {who}; joints settling, obs normal.",
    "{Who}. Active rheumatoid disease despite current therapy. Dose escalated after specialist review."],
   [M("methotrexate", "INCREASE", "20 mg", "po", "weekly", "ongoing synovitis on 15 mg weekly", tags=("antifolate",)),
    M("folic acid", "START", "5 mg", "po", "weekly", "reduces methotrexate side effects; taken on a different day", no_ten=True)],
   [C("a sore throat, mouth ulcers or unexplained bruising develop", "send an urgent FBC and withhold methotrexate until reviewed",
      "side effects appear", "review the medication", "check it and hold that")],
   [T("FBC and liver function", "LAB_TEST", "Methotrexate dose increases need blood monitoring for marrow and liver toxicity.", 14, 40, kind="monitor", for_drug="methotrexate",
      stmt="Monitoring bloods due."),
    T("Occupational therapy review", "CONSULTATION", "Struggling with buttons and jars since the flare.", 14, 40, bare=True)],
   ("paracetamol", "nicotine")),

 S("stroke", "stroke", "WATCHER", "any", (55, 90),
   ["{Who} w/ left MCA ischaemic stroke, outside the thrombolysis window. Right arm weakness, mild dysphasia. NPO until swallow assessed.",
    "Acute ischaemic stroke, {who}. GCS 14, failed the bedside swallow so NPO; neuro obs ongoing.",
    "{Who}. New right hemiparesis, CT excludes haemorrhage. Keep NPO pending speech therapy."],
   [M("aspirin", "START", "300 mg", "pr", "od", "ischaemic stroke with haemorrhage excluded on CT", tags=("nsaid",)),
    M("sodium chloride 0.9%", "START", "1 L", "iv", "q12h", "maintenance fluid while the swallow is unsafe", tags=("fluid",)),
    M("amlodipine", "HOLD", "5 mg", "po", "od", "permissive hypertension in the first 24 hours and unsafe swallow", stmt="Amlodipine on hold.", anti="Amlodipine to be given tonight as usual.")],
   [C("GCS falls by 2 or more points or weakness worsens", "arrange an urgent repeat CT head and call the stroke registrar",
      "neurology changes", "reassess as appropriate", "get another and tell them"),
    C("temperature is above 37.5 C", "give paracetamol 1 g IV and assess for aspiration",
      "they feel hot", "treat the temperature if needed", "give something and check")],
   [T("Speech and language swallow assessment", "CONSULTATION", "Cannot take food, fluid or tablets until the swallow is shown to be safe.", 4, 14, always=True),
    T("Carotid Doppler", "OTHER", "Significant stenosis would make this patient a surgical candidate.", 16, 40, bare=True),
    T("Lipid profile result", "LAB_TEST", "Sets the statin target for secondary prevention.", 12, 30, bare=True, stmt="Lipids sent.")],
   (), npo=True, noheparin=True),

 S("seizure", "neurology", "WATCHER", "any", (19, 70),
   ["{Who} after two generalised seizures in the last 24 hours, back to baseline. New diagnosis of epilepsy.",
    "Seizure admission: {who}, two tonic-clonic fits, post-ictal for 40 minutes, now alert.",
    "{Who}. Witnessed convulsions at home. CT normal. Antiseizure medicine begun."],
   [M("levetiracetam", "START", "500 mg", "po", "bd", "two unprovoked generalised seizures within 24 hours")],
   [C("a seizure lasts longer than 5 minutes", "give lorazepam 4 mg IV and put out a medical emergency call",
      "there is another fit", "give something to stop it", "give it and call"),
    C("mood becomes very low or aggressive", "discuss changing the antiseizure drug with the neurology registrar",
      "behaviour is off", "review as needed", "talk to them about swapping")],
   [T("EEG", "OTHER", "Helps classify the epilepsy and choose long-term treatment.", 20, 60, bare=True),
    T("Driving advice discussion", "OTHER", "Patient drives to work and must be told of the legal restriction.", 10, 30)],
   ORAL_EXTRAS),

 S("aws", "gastroenterology", "WATCHER", "any", (30, 68),
   ["{Who} w/ alcohol withdrawal: tremor, sweating, CIWA 16. No seizures so far.",
    "Admitted intoxicated, now withdrawing. {Who}, drinks about 80 units a week, CIWA 17 and climbing.",
    "{Who}. Alcohol dependence, early withdrawal; agitated but redirectable."],
   [M("chlordiazepoxide", "START", "30 mg", "po", "qds", "moderate alcohol withdrawal with CIWA score above 15"),
    M("thiamine (Pabrinex)", "START", "2 pairs", "iv", "tds", "prevention of Wernicke encephalopathy", no_ten=True)],
   [C("CIWA score is 20 or more", "give an extra 20 mg chlordiazepoxide and call the medical SHO",
      "withdrawal looks bad", "give extra as required", "give more of it"),
    C("new confusion, unsteadiness or eye signs appear", "treat as Wernicke encephalopathy and call the registrar",
      "they are not quite right", "manage as appropriate", "treat it and ring")],
   [T("CIWA scoring every 2 hours", "MONITORING", "Sedative dosing follows the score and over-sedation must be caught.", 1, 3, kind="monitor", for_drug="chlordiazepoxide"),
    T("Alcohol liaison referral", "CONSULTATION", "Patient says they want help to stop drinking.", 10, 30, bare=True),
    T("Repeat magnesium and phosphate", "LAB_TEST", "Refeeding and withdrawal both lower these levels.", 10, 22, bare=True)],
   ("omeprazole", "ondansetron", "nicotine", "enoxaparin")),

 S("hipop", "orthopaedics", "STABLE", "any", (68, 95),
   ["{Who} day 1 after right hemiarthroplasty. Wound dry, neurovascularly intact, pain controlled.",
    "Post-op hip, {who}. Sat out in the chair, eating and drinking, obs within range.",
    "{Who}. Recovering well from hip surgery yesterday; now mobilising with a frame."],
   [M("enoxaparin", "START", "40 mg", "sc", "od", "venous thromboembolism prophylaxis after hip surgery", tags=("anticoag",)),
    M("paracetamol", "START", "1 g", "po", "qds", "regular background pain relief after surgery", tags=("paracetamol",)),
    M("oxycodone", "START", "2.5 mg", "po", "prn:breakthrough pain", "pain on movement not covered by paracetamol", tags=("opioid",))],
   [C("RR falls below 10 or the patient is hard to rouse", "stop opioids, give naloxone 100 micrograms IV and call the doctor",
      "the pain relief is causing trouble", "reverse if needed", "stop it and give the other"),
    C("the calf becomes swollen or painful", "ask the on-call doctor to assess for DVT the same shift",
      "the leg looks different", "get it looked at sometime", "ask them to look")],
   [T("Post-operative haemoglobin", "LAB_TEST", "Blood loss in theatre was 600 mL.", 4, 16, bare=True, stmt="Post-op Hb awaited."),
    T("Check X-ray review", "FOLLOW_UP", "Prosthesis position must be confirmed before full weight bearing.", 8, 24),
    T("Physiotherapy mobilisation", "OTHER", "Early mobilisation lowers the risk of chest infection and clots.", 8, 24, bare=True)],
   ("senna", "omeprazole", "nicotine")),

 S("appx", "general surgery", "WATCHER", "any", (16, 50),
   ["{Who} w/ acute appendicitis on ultrasound. Tender in the right iliac fossa, temp 38.1. NPO, consented for theatre.",
    "Appendicitis, listed for laparoscopy. {Who}, NPO since arrival, pain reasonably controlled.",
    "{Who}. Right iliac fossa pain and raised inflammatory markers; booked for appendicectomy, keep NPO."],
   [M("co-amoxiclav", "START", "1.2 g", "iv", "q8h", "acute appendicitis before surgery"),
    M("morphine", "START", "5 mg", "iv", "prn:severe abdominal pain", "pain score 8 out of 10 from the appendicitis", tags=("opioid",)),
    M("sodium chloride 0.9%", "START", "1 L", "iv", "q8h", "maintenance fluid while nil by mouth", tags=("fluid",))],
   [C("pain becomes generalised or BP drops below 100 systolic", "call the surgical registrar at once about possible perforation",
      "the abdomen is worse", "review as appropriate", "ring them about it"),
    C("temperature rises above 39 C", "take blood cultures and tell the surgical registrar",
      "fever goes up", "do the needed tests", "take them and tell")],
   [T("Group and save before theatre", "LAB_TEST", "A valid sample is required before the patient goes to theatre.", preop=True),
    T("Pregnancy test or confirm not applicable", "LAB_TEST", "Must be documented before anaesthetic.", preop=True, female_only=True, always=True)],
   NBM_EXTRAS, npo=True, theatre=True),

 S("chole", "general surgery", "STABLE", "any", (35, 72),
   ["{Who} w/ acute cholecystitis, settling. Listed for laparoscopic cholecystectomy; NPO for surgery.",
    "Gallbladder inflammation, {who}, apyrexial today, for theatre. NPO for surgery.",
    "{Who}. Cholecystitis improving on antibiotics, on the emergency list for surgery; NPO for surgery."],
   [M("ceftriaxone", "START", "2 g", "iv", "od", "acute cholecystitis with right upper quadrant pain and fever on admission")],
   [C("temperature exceeds 38 C or jaundice appears", "repeat liver function and call the surgical registrar",
      "things change", "investigate as needed", "do it again and ring")],
   [T("Coagulation screen before theatre", "LAB_TEST", "Deranged liver tests make a clotting check necessary before surgery.", preop=True),
    T("Mark consent form complete", "OTHER", "Consent was discussed but the signed form is not yet in the notes.", preop=True)],
   NBM_EXTRAS, npo=True, theatre=True),

 S("nof", "orthopaedics", "WATCHER", "any", (72, 96),
   ["{Who} w/ displaced neck of femur fracture after a fall. NPO, on the trauma list.",
    "Fractured hip, {who}, for surgery. Pain managed after a fascia iliaca block; NPO.",
    "{Who}. Fall at home, intracapsular hip fracture, frail. Keep NPO for theatre."],
   [M("paracetamol", "START", "1 g", "iv", "qds", "fracture pain while nil by mouth", tags=("paracetamol",)),
    M("sodium chloride 0.9%", "START", "1 L", "iv", "q12h", "maintenance fluid for a frail patient who is nil by mouth", tags=("fluid",))],
   [C("new confusion develops", "do a 4AT, check for retention and hypoxia and call the orthogeriatric SHO",
      "they are not themselves", "deal with it appropriately", "check them and call"),
    C("SpO2 falls below 92%", "give oxygen and ask the medical registrar to assess before theatre",
      "breathing seems off", "support if necessary", "give it and ask")],
   [T("Group and save before theatre", "LAB_TEST", "Surgery carries a risk of blood loss needing transfusion.", preop=True),
    T("Anaesthetic review", "CONSULTATION", "Known aortic sclerosis needs an anaesthetic opinion before surgery.", preop=True)],
   ("ondansetron", "enoxaparin", "nicotine"), npo=True, theatre=True),

 S("sbo", "general surgery", "WATCHER", "any", (45, 85),
   ["{Who} w/ small bowel obstruction, likely adhesional. NG tube on free drainage, NPO, abdomen distended but soft.",
    "Bowel obstruction being managed conservatively. {Who}, NPO, 800 mL NG output in the last 12 hours.",
    "{Who}. Vomiting and colicky pain, CT shows adhesional obstruction. NPO, drip and suck."],
   [M("sodium chloride 0.9%", "START", "1 L", "iv", "q8h", "replacement of nasogastric losses and maintenance", tags=("fluid",)),
    M("cyclizine", "START", "50 mg", "iv", "prn:nausea", "nausea despite the nasogastric tube"),
    M("bendroflumethiazide", "HOLD", "2.5 mg", "po", "od", "nil by mouth and dehydrated", stmt="Bendroflumethiazide is paused.", anti="Bendroflumethiazide to be taken as normal.")],
   [C("pain becomes constant or lactate rises above 2", "call the surgical registrar immediately about strangulation",
      "pain alters", "reassess when appropriate", "ring about going"),
    C("NG output exceeds 500 mL in 4 hours", "add a replacement litre and recheck potassium",
      "a lot comes up", "replace losses as needed", "give another one")],
   [T("Repeat U&E", "LAB_TEST", "Large nasogastric losses cause low potassium.", 8, 16, stmt="Next U&E outstanding."),
    T("Water-soluble contrast follow-through film", "OTHER", "Contrast in the colon predicts that surgery can be avoided.", 8, 24, bare=True),
    T("Strict fluid balance chart", "MONITORING", "Replacement volumes are calculated from measured losses.", 3, 8)],
   ("paracetamol_iv", "enoxaparin", "nicotine"), npo=True),

 S("delirium", "elderly care", "STABLE", "any", (76, 97),
   ["{Who} from a care home w/ delirium from a UTI. More orientated today, eating w/ encouragement.",
    "Delirium improving: {who}, lower urinary infection, sleeping better, no falls this shift.",
    "{Who}. Confusion on a background of mild dementia, treating urine infection. Family say nearly back to usual."],
   [M("nitrofurantoin", "START", "100 mg", "po", "bd", "lower urinary tract infection with eGFR 70"),
    M("amitriptyline", "STOP", "25 mg", "po", "on", "anticholinergic effect is worsening confusion", stmt="Amitriptyline has been stopped.", anti="Amitriptyline to carry on at bedtime.")],
   [C("agitation puts the patient or others at risk and de-escalation fails", "call the doctor to assess before any sedative is given",
      "behaviour becomes difficult", "settle as needed", "call about giving something")],
   [T("4AT delirium score each shift", "MONITORING", "Shows whether cognition is returning to baseline.", 3, 10, bare=True),
    T("Speak to care home about baseline", "FOLLOW_UP", "Usual mobility and continence are needed to plan d/c.", 8, 30),
    T("Falls risk reassessment", "MONITORING", "Confused and getting up without the frame.", 3, 12)],
   ("paracetamol", "senna", "enoxaparin")),

 S("pod", "acute medicine", "WATCHER", "any", (18, 45),
   ["{Who} after a staggered paracetamol overdose. Acetylcysteine running; medically stable, mood low.",
    "Paracetamol overdose, {who}. Antidote in progress, ALT mildly raised, 1:1 observation.",
    "{Who}. Took about 24 g of paracetamol over a day. On the acetylcysteine protocol."],
   [M("acetylcysteine", "START", "10.5 g", "iv", "inf", "staggered paracetamol overdose above the treatment threshold", no_ten=True)],
   [C("a rash, wheeze or flushing starts during the infusion", "pause the infusion, give chlorphenamine 10 mg IV and call the doctor before restarting",
      "there is a reaction", "manage the reaction", "stop and restart it"),
    C("the patient tries to leave", "call the doctor and psychiatric liaison for a capacity assessment",
      "they are unhappy", "handle appropriately", "call them over")],
   [T("Repeat LFT and INR", "LAB_TEST", "Decides whether the antidote can stop when the infusion ends.", 8, 18, bare=True, kind="monitor", for_drug="acetylcysteine", stmt="End-of-infusion bloods pending."),
    T("Psychiatric liaison assessment", "CONSULTATION", "Self-harm risk must be assessed before any d/c.", 8, 24, bare=True)],
   ("ondansetron",)),

 S("cellulitis", "acute medicine", "STABLE", "any", (30, 80),
   ["{Who} w/ left lower leg cellulitis. Redness within the marked line, apyrexial, mobile.",
    "Cellulitis of the shin, {who}. Less hot and tender than yesterday.",
    "{Who}. Spreading skin infection after a scratch; now receding on IV treatment."],
   [M("flucloxacillin", "START", "1 g", "iv", "qds", "lower limb cellulitis that failed oral treatment")],
   [C("redness spreads beyond the marked border or pain becomes severe", "call the doctor to assess for necrotising infection",
      "the leg looks worse", "review when able", "ask them to check it")],
   [T("Photograph and mark the margin", "MONITORING", "Gives an objective comparison for the next review.", 3, 12, bare=True),
    T("Repeat CRP", "LAB_TEST", "Supports the switch to PO antibiotics if falling.", 10, 26, bare=True, stmt="CRP repeat to come.")],
   ORAL_EXTRAS),

 S("asthma", "respiratory", "WATCHER", "any", (17, 55),
   ["{Who} w/ acute asthma. PEF 55% of best after nebulisers, speaking in full sentences now; still SOB walking.",
    "Asthma attack, {who}. Improved from severe to moderate; wheeze persists.",
    "{Who}. Exacerbation triggered by a cold. Sats 96% on air, PEF 260 (best 450)."],
   [M("prednisolone", "START", "40 mg", "po", "od", "acute asthma with peak flow below 75% of best"),
    M("salbutamol", "START", "5 mg", "neb", "q4h", "persistent wheeze and reduced peak flow")],
   [C("PEF falls below 50% of best or the patient cannot complete sentences", "give back-to-back salbutamol, ipratropium 500 micrograms and call the medical registrar",
      "breathing gets difficult", "give more treatment", "give them again and ring"),
    C("the chest goes quiet or the patient tires", "put out a medical emergency call for critical care review",
      "things take a turn", "escalate if needed", "call them in")],
   [T("Peak flow before and after nebulisers", "MONITORING", "Trend decides whether nebulisers can be spaced out.", 3, 8, bare=True),
    T("Asthma nurse review", "CONSULTATION", "No written action plan and poor preventer adherence.", 12, 36)],
   ("paracetamol", "nicotine", "omeprazole")),

 S("preeclampsia", "obstetrics", "WATCHER", "female", (19, 42),
   ["{Who} at 36 weeks w/ pre-eclampsia. BP 152/102 after treatment, mild headache, CTG reassuring.",
    "Pre-eclampsia, {who}, 35+4 weeks. Proteinuria and raised BP; fetal movements felt.",
    "{Who}. 37 weeks, hypertension w/ protein in the urine, fetal movements normal."],
   [M("labetalol", "START", "200 mg", "po", "bd", "blood pressure 162/108 with proteinuria")],
   [C("BP is 160/110 or higher on two readings 15 minutes apart", "give oral nifedipine 10 mg and call the obstetric registrar",
      "BP climbs", "treat the pressure", "give the next one and call"),
    C("severe headache, visual disturbance or epigastric pain occurs", "call the obstetric registrar urgently about magnesium sulfate",
      "new symptoms start", "act as appropriate", "ring about the magnesium thing")],
   [T("Repeat platelets and liver enzymes", "LAB_TEST", "Falling platelets or rising ALT would indicate HELLP syndrome.", 5, 12, stmt="PET bloods due again."),
    T("CTG", "MONITORING", "Daily fetal heart tracing is required while BP is unstable.", 3, 10, bare=True)],
   (), ),

 S("lithium", "psychiatry liaison", "WATCHER", "any", (30, 75),
   ["{Who} w/ lithium toxicity (level 1.9) after dehydration. Coarse tremor and unsteadiness, alert.",
    "Lithium level high in a {who} w/ bipolar disorder, following diarrhoea. Tremor improving w/ fluids.",
    "{Who}. Chronic lithium toxicity, mildly ataxic; being rehydrated and monitored."],
   [M("lithium carbonate", "HOLD", "800 mg", "po", "on", "serum level 1.9 with neurological signs", stmt="Lithium is on hold.", anti="Lithium to be given at night as usual."),
    M("sodium chloride 0.9%", "START", "1 L", "iv", "q8h", "dehydration is reducing lithium clearance", tags=("fluid",))],
   [C("confusion, myoclonus or a seizure occurs", "call the medical registrar and the renal team about haemodialysis",
      "neuro signs worsen", "manage as indicated", "ring them for it")],
   [T("Repeat lithium level", "LAB_TEST", "Sample taken at {t0}; repeat no sooner than {k} hours afterwards to confirm the level is falling.", kind="timed", k=6, always=True,
      stmt="Repeat lithium level pending."),
    T("Psychiatry review of mood plan", "CONSULTATION", "Mood stability needs a plan while lithium is stopped.", 14, 40, bare=True)],
   ("paracetamol", "enoxaparin", "nicotine")),

 S("parkinsons", "elderly care", "STABLE", "any", (62, 90),
   ["{Who} w/ Parkinson's disease admitted after a fall, no fracture. Timing of tablets is critical; mobility near baseline.",
    "Fall without injury, {who}, known Parkinson's. Worse stiffness when doses were late.",
    "{Who}. Parkinson's, admitted for mobility decline; improving since dose adjustment."],
   [M("co-careldopa", "INCREASE", "125 mg", "po", "qds", "end-of-dose stiffness causing falls on three daily doses")],
   [C("the patient cannot swallow the tablets", "call the doctor the same hour to convert to a rotigotine patch",
      "tablets become a problem", "find another way", "switch it over to the patch thing")],
   [T("Lying and standing blood pressure", "MONITORING", "A postural drop would explain falls and limit the dose.", 3, 14, bare=True),
    T("Parkinson's nurse review", "CONSULTATION", "Regimen changed during this admission.", 14, 40),
    T("Physiotherapy gait assessment", "CONSULTATION", "Needs a safe walking aid before going home.", 10, 30)],
   ("paracetamol", "senna", "enoxaparin")),

 S("transplant", "renal", "WATCHER", "any", (25, 70),
   ["{Who} w/ a kidney transplant two years ago, admitted w/ rising creatinine and a low tacrolimus level. Passing urine, apyrexial.",
    "Transplant kidney function down in a {who} after missed doses. Comfortable, graft not tender.",
    "{Who}. Renal transplant recipient, creatinine 180 from a baseline of 120; immunosuppression being adjusted."],
   [M("tacrolimus", "INCREASE", "4 mg", "po", "bd", "trough level of 3 is below the target range for this graft",
      stmt="Tacrolimus dose has gone up.", anti="Tacrolimus to stay at the previous dose.")],
   [C("temperature is above 38 C or the graft becomes tender", "send blood and urine cultures and call the transplant registrar",
      "there are concerns about the graft", "", ""),
    C("heart rate rises above 100 or urine output falls", "check fluid balance and discuss rejection with the transplant registrar",
      "observations drift", "", "")],
   [T("Tacrolimus trough level", "LAB_TEST", "Level is taken just before the dose due at {tdose}; dosing depends on it.", kind="level", for_drug="tacrolimus",
      stmt="Tacrolimus trough to be taken."),
    T("Repeat creatinine and electrolytes", "LAB_TEST", "A further rise would prompt a graft biopsy.", 8, 18, bare=True),
    T("Graft ultrasound", "OTHER", "Obstruction and poor blood flow need excluding.", 8, 30, bare=True)],
   ("paracetamol", "omeprazole", "senna")),
]

# Degraded contingency wordings, keyed by the precise condition.
# soft_condition: a judgement with no threshold.  soft_action: sounds like a
# plan but leaves out the drug, amount or person.  ref_action: 'it', 'them' or
# 'the other one' that the condition cannot resolve.
SOFT_CONDITIONS = {
    "there is any haemoptysis or other major bleeding": "the bleeding becomes concerning",
    "there is further haematemesis or systolic BP falls below 90": "the bleeding looks significant",
    "a seizure lasts longer than 5 minutes": "a seizure goes on for a while",
    "a rash, wheeze or flushing starts during the infusion": "the infusion is not being tolerated well",
    "temperature exceeds 38 C or jaundice appears": "the gallbladder picture looks worse",
    "the patient cannot swallow the tablets": "the medicines become difficult",
}

DEGRADED = {  # precise condition: (soft_action, ref_action)
    "SpO2 stays below 92% on 2 L": ("turn the oxygen up and ask for a senior review", "switch to the other one and recheck it"),
    "temperature goes above 38.5 C": ("send the usual samples and think about the treatment", "send them off and change it"),
    "repeat gas shows pH below 7.35 with a rising pCO2": ("escalate the breathing support and let a senior know", "set that up and tell them"),
    "SpO2 rises above 92%": ("reduce the oxygen a bit and recheck later", "change it to the other one"),
    "systolic BP drops below 90 or HR rises above 120": ("get senior help and arrange further imaging", "ring them about doing the other thing"),
    "there is any haemoptysis or other major bleeding": ("act on the anticoagulation and send some bloods", "stop that one and check them"),
    "chest pain recurs and lasts more than 10 minutes despite GTN": ("do the cardiac checks again and let somebody know", "do another and send it to them"),
    "telemetry shows sustained VT or new heart block": ("get the equipment ready and let somebody know", "put them on and ring the usual number"),
    "heart rate stays above 130 for 30 minutes": ("give a further rate-control drug and call for advice", "give the other one and call them"),
    "systolic BP falls below 90 or there is chest pain": ("think about treating the rhythm and involve a senior", "get them to do it"),
    "urine output is under 100 mL in the 2 hours after a dose": ("check the bladder and give some more diuretic", "scan and then give more of it"),
    "SpO2 drops below 92% or RR rises above 28": ("support the breathing and get a review", "start it and let them know"),
    "urine output is below 30 mL/h for 2 consecutive hours": ("give a fluid bolus and inform a doctor", "give another of those"),
    "potassium is 6.0 or higher": ("start potassium treatment and mention it to someone", "start that one and ring them"),
    "QRS widens further or the heart rate falls below 40": ("give another dose of the cardiac protection and call for help", "give it again and ring them"),
    "potassium is still above 6.5 after treatment": ("speak to a senior about other options", "ring them to arrange it"),
    "there is further haematemesis or systolic BP falls below 90": ("start blood replacement and ask for help", "start that and call them"),
    "haemoglobin is below 70": ("top up the blood as needed", "give another one of those"),
    "MAP remains below 65 after a further 500 mL bolus": ("ask for a higher level of care", "speak to them about starting it"),
    "urine output is under 0.5 mL/kg/h over 2 hours": ("give more fluid and ask a doctor to look", "do more of the same"),
    "temperature rises above 38 C or new back pain appears": ("send whatever cultures are needed and seek advice", "send them again and ring"),
    "urine output falls or creatinine rises by more than 25%": ("adjust the antibiotic dose after advice", "skip that one and ask them"),
    "temperature goes above 38 C again": ("send some samples and ask about a scan", "send those and ask them"),
    "capillary glucose falls below 14 mmol/L": ("add some glucose and carry on with insulin", "put up the other bag alongside it"),
    "potassium is below 3.5 mmol/L": ("top up the potassium and let a doctor know", "add some of it and call them"),
    "capillary glucose is above 20 mmol/L": ("do a further blood test and inform a doctor", "check the other thing and tell them"),
    "there is any significant bleeding or a head injury": ("reverse the anticoagulation and get specialist advice", "give it and ring them"),
    "INR is still above 8 tomorrow": ("give some more reversal agent", "give the same again"),
    "systolic BP is below 90 after a 500 mL bolus": ("give more support for the blood pressure and escalate", "speak to them and then them"),
    "fever persists 48 hours after starting antibiotics": ("get some advice on the antibiotics", "ask them about adding the other one"),
    "a sore throat, mouth ulcers or unexplained bruising develop": ("check some bloods and think about the medicines", "check those and hold that one"),
    "GCS falls by 2 or more points or weakness worsens": ("arrange more imaging and inform a senior", "get another and tell them"),
    "temperature is above 37.5 C": ("make them comfortable and watch the chest", "give one and check for it"),
    "a seizure lasts longer than 5 minutes": ("give rescue medication and call for help", "give them one and call"),
    "mood becomes very low or aggressive": ("think about changing the medication with a specialist", "talk to them about swapping it"),
    "CIWA score is 20 or more": ("give an extra sedative dose and inform a doctor", "give more of that and tell them"),
    "new confusion, unsteadiness or eye signs appear": ("top up the vitamins and ask for review", "treat them with it and ring"),
    "RR falls below 10 or the patient is hard to rouse": ("cut back the pain relief and reverse if necessary", "stop those and give the other"),
    "the calf becomes swollen or painful": ("ask for the leg to be assessed", "ask them to look at that"),
    "new confusion develops": ("screen for the common causes and ask for a senior view", "check those and call them"),
    "SpO2 falls below 92%": ("support the breathing and get an opinion", "give it and ask them"),
    "pain becomes constant or lactate rises above 2": ("reassess the abdomen and mention it to a senior", "ring them about that"),
    "NG output exceeds 500 mL in 4 hours": ("give replacement fluid and check the bloods", "give another one and check them"),
    "agitation puts the patient or others at risk and de-escalation fails": ("make sure things have been looked at before giving anything", "call them about giving some"),
    "a rash, wheeze or flushing starts during the infusion": ("treat the reaction and restart once it settles", "stop that, give them and restart"),
    "the patient tries to leave": ("get the right people involved before anything else happens", "get them over to do one"),
    "redness spreads beyond the marked border or pain becomes severe": ("consider whether the infection is deeper", "ask them to check for that"),
    "PEF falls below 50% of best or the patient cannot complete sentences": ("give more nebulisers and call for senior help", "give them again and ring"),
    "the chest goes quiet or the patient tires": ("step up the level of care and get another opinion", "call them in for that"),
    "BP is 160/110 or higher on two readings 15 minutes apart": ("give a further blood pressure drug and tell obstetrics", "give the next one and call them"),
    "severe headache, visual disturbance or epigastric pain occurs": ("ask obstetrics about seizure prevention", "ring about the other treatment"),
    "confusion, myoclonus or a seizure occurs": ("seek advice about removing the drug from the blood", "ring them for that"),
    "the patient cannot swallow the tablets": ("have the medicine changed to a non-oral form", "switch them over to the other one"),
    "temperature rises above 39 C": ("send some samples and mention it to the team", "take those and tell them"),
    "pain becomes generalised or BP drops below 100 systolic": ("tell the surgeons the picture may have changed", "ring them about that"),
    "temperature exceeds 38 C or jaundice appears": ("repeat some bloods and involve the surgeons", "do them again and ring"),
    "heart rate rises above 100 or urine output falls": ("check the graft and discuss with the transplant team", "ask them about doing one"),
    "temperature is above 38 C or the graft becomes tender": ("send some samples and seek advice", "send them and ask about it"),
}

# Other ways of saying the same clean thing, so that cases do not repeat word for word.
ALT_REASONS = {
    "right lower lobe consolidation with fever and raised CRP": ("chest film shows right basal pneumonia and temperature was 38.6", "bacterial pneumonia of the right lower lobe needing intravenous treatment"),
    "atypical cover for community-acquired pneumonia needing oxygen": ("to cover atypical organisms while oxygen dependent",),
    "5-day course for wheeze and increased breathlessness": ("short course to settle airway inflammation in this COPD flare",),
    "widespread expiratory wheeze on auscultation": ("bronchospasm with wheeze in both lungs",),
    "purulent sputum suggesting bacterial exacerbation": ("sputum has turned green and increased in volume",),
    "segmental PE on CTPA; loading dose for the first 7 days": ("higher first-week dose to treat the segmental embolus seen on CTPA",),
    "antiplatelet cover for NSTEMI awaiting angiography": ("to limit further clot in the coronary artery before angiography",),
    "secondary prevention after acute coronary syndrome": ("to lower the risk of a further heart attack after this NSTEMI",),
    "ventricular rate still fast on the previous 2.5 mg": ("heart rate remains above target despite 2.5 mg",),
    "stroke prevention, CHA2DS2-VASc score 4": ("new AF with a CHA2DS2-VASc of 4, so clot risk is high",),
    "persistent pulmonary oedema despite 40 mg twice daily": ("still fluid overloaded with crackles on the lower dose",),
    "volume depletion with postural drop in blood pressure": ("dry mucosae and a postural fall in BP from fluid loss",),
    "acute kidney injury with creatinine 240": ("creatinine has risen from 95 to 240",),
    "lactate 4.1 and systolic BP under 90": ("septic with hypotension and lactate of 4.1",),
    "sepsis of urinary origin with hypotension": ("broad cover for a urinary source causing low blood pressure",),
    "febrile neutropenia with haemodynamic instability": ("fever with neutrophils 0.2 and low blood pressure",),
    "neutrophil count 0.2 with sepsis": ("to speed neutrophil recovery while septic",),
    "ketones 5.8 with metabolic acidosis": ("to suppress ketone production in DKA",),
    "fluid deficit from osmotic diuresis and vomiting": ("large fluid and potassium losses from DKA",),
    "MRSA bacteraemia confirmed on two culture bottles": ("both blood culture bottles grew MRSA",),
    "venous thromboembolism prophylaxis after hip surgery": ("to prevent leg and lung clots while mobility is limited after the hemiarthroplasty",),
    "regular background pain relief after surgery": ("wound and hip pain expected for several days after the operation",),
    "acute appendicitis before surgery": ("cover for appendicitis until the appendix is removed",),
    "maintenance fluid while nil by mouth": ("cannot drink while waiting for theatre",),
    "replacement of nasogastric losses and maintenance": ("to make up what is draining from the NG tube",),
    "two unprovoked generalised seizures within 24 hours": ("to prevent a further fit after two tonic-clonic seizures",),
    "moderate alcohol withdrawal with CIWA score above 15": ("tremor and sweating with a CIWA over 15",),
    "lower urinary tract infection with eGFR 70": ("urine infection driving the delirium; kidney function allows this drug",),
    "lower limb cellulitis that failed oral treatment": ("leg infection spread despite a course of tablets",),
    "fracture pain while nil by mouth": ("hip pain on any movement and unable to take tablets",),
    "INR above 8 carries a high risk of bleeding": ("over-anticoagulated, so further doses would add bleeding risk",),
    "blood pressure 162/108 with proteinuria": ("severe-range readings and protein in the urine",),
    "end-of-dose stiffness causing falls on three daily doses": ("tablets wearing off before the next dose, with falls",),
}

ALT_DESCRIPTIONS = {
    "Update next of kin": ("Next of kin asked for an update once the next results are back.", "Relatives were promised a call once the next review is done."),
    "Check pressure areas": ("Less active than usual since admission, so inspect heels and sacrum.", "Skin was last checked on admission and activity is still reduced."),
    "Dietitian referral": ("Nutrition screen on admission scored as high risk.", "Has been eating less than half of meals for a week."),
    "Confirm home medicines with GP record": ("Medicines brought in do not cover everything the patient mentioned.", "Drug history rests on memory alone so far."),
    "Occupational therapy home assessment": ("Needs help with washing and may not manage alone at home.",),
    "Repeat FBC": ("Platelet count needs watching after starting a blood thinner.",),
    "Repeat U&E": ("Kidney function and potassium need a further check.",),
}

ALT_SUMMARIES = {
    "cap": ("{Who} treated for right-sided pneumonia. Saturating 94% on 2 L, temperature settling, still coughing up sputum.",),
    "copd": ("Breathless {who} w/ COPD exacerbation; on controlled oxygen for CO2 retention, target 88-92%.",),
    "pe": ("{Who} w/ new segmental pulmonary embolus on CTPA, sats 95%, HR 108. First dose of anticoagulant given.",),
    "nstemi": ("Troponin-positive chest pain in a {who}. NSTEMI pathway, for angiogram; symptom free at present.",),
    "af": ("{Who} in atrial fibrillation, rate now about 105 from 130. Comfortable at rest, BP stable.",),
    "hf": ("{Who} w/ worsening heart failure, breathless and oedematous. On IV diuretic w/ strict fluid balance.",),
    "aki": ("Kidney function sharply worse in a {who} after several days of vomiting; being rehydrated.",),
    "urosepsis": ("{Who} w/ sepsis from a urine infection, BP still soft at 96/60 after fluid, lactate was 4.1.",),
    "mrsa": ("{Who} being treated for MRSA in the bloodstream; cannula removed, temperature now normal.",),
    "pyelo": ("{Who} on IV antibiotic for a kidney infection; loin pain easing and no fever today.",),
    "neutsepsis": ("Chemotherapy patient, {who}, w/ fever 38.9 and neutrophils 0.2. BP 92/55 despite a bolus.",),
    "stroke": ("{Who} w/ new ischaemic stroke and unsafe swallow. NPO; right-sided weakness unchanged since admission.",),
    "cellulitis": ("{Who} receiving IV antibiotic for cellulitis of the left leg; margin marked, no spread today.",),
    "asthma": ("{Who} recovering from an asthma attack; PEF 260 after nebulisers, wheeze still audible.",),
    "lithium": ("{Who} rehydrating after lithium toxicity; level was 1.9, tremor easing.",),
    "seizure": ("{Who} w/ newly diagnosed epilepsy following two convulsions; alert and oriented now.",),
    "aws": ("{Who} in alcohol withdrawal, shaky and sweating, CIWA 16. Drinks heavily every day.",),
    "inr": ("{Who} on warfarin found to have an INR of 8.4; no active bleeding.",),
}

# --------------------------------------------------------------------------
# Allergies and optional medicines
# --------------------------------------------------------------------------

GENERIC_REACTIONS = ("anaphylaxis", "angioedema", "urticaria", "widespread rash")

# (substance, tags that must not appear on any drug in the case, reaction, severity)
ALLERGIES = (
    ("Penicillin", ("penicillin", "betalactam"), "anaphylaxis", "SEVERE"),
    ("Penicillin", ("penicillin", "betalactam"), "widespread rash", "MODERATE"),
    ("Cefalexin", ("penicillin", "betalactam"), "angioedema", "SEVERE"),
    ("Trimethoprim", ("trimethoprim",), "widespread rash", "MODERATE"),
    ("Erythromycin", ("macrolide",), "urticaria", "MILD"),
    ("Aspirin", ("nsaid",), "angioedema", "SEVERE"),
    ("Sulfasalazine", ("sulfonamide",), "widespread rash", "MODERATE"),
    ("Phenytoin", ("phenytoin",), "widespread rash", "SEVERE"),
    ("Iodinated contrast", ("contrast",), "urticaria", "MODERATE"),
    ("Latex", (), "contact dermatitis", "MILD"),
    ("Chlorhexidine", (), "anaphylaxis", "SEVERE"),
    ("Adhesive dressings", ("adhesive",), "blistering skin", "MILD"),
    ("Ibuprofen", ("nsaid",), "urticaria", "MODERATE"),
    ("Codeine", ("opioid",), "severe vomiting", "MODERATE"),
    ("Kiwi fruit", (), "lip swelling", "MODERATE"),
)

DRUG_TAGS = {
    "co-amoxiclav": ("penicillin", "betalactam"), "piperacillin-tazobactam": ("penicillin", "betalactam"),
    "flucloxacillin": ("penicillin", "betalactam"), "ceftriaxone": ("betalactam",), "meropenem": ("betalactam",),
    "clarithromycin": ("macrolide",), "nitrofurantoin": (), "aspirin": ("nsaid",),
    "morphine": ("opioid",), "oxycodone": ("opioid",),
}

# Which allergy label makes which started drug unsafe without naming it.
CROSS_ALLERGY = {
    "co-amoxiclav": "Penicillin", "piperacillin-tazobactam": "Penicillin", "flucloxacillin": "Penicillin",
    "aspirin": "Ibuprofen", "clarithromycin": "Erythromycin",
}

EXTRA_MEDS = {
    "paracetamol": [M("paracetamol", "START", "1 g", "po", "qds", r, tags=("paracetamol",)) for r in
                    ("headache and general aches since admission", "long-standing back pain flaring on the ward",
                     "pain score 4 limiting sleep and movement", "sore shoulder from lying on the trolley",
                     "sprained wrist that is still sore")],
    "paracetamol_iv": [M("paracetamol", "START", "1 g", "iv", "qds", r, tags=("paracetamol",)) for r in
                       ("pain while unable to take tablets", "headache and discomfort while nil by mouth",
                        "aching that cannot be treated by mouth at present")],
    "paracetamol_fever": [M("paracetamol", "START", "1 g", "iv", "qds", r, tags=("paracetamol",)) for r in
                          ("discomfort from fever and rigors", "high temperature with aching and shivering")],
    "omeprazole": [M("omeprazole", "START", "20 mg", "po", "od", r, no_ten=True) for r in
                   ("new dyspepsia and reflux symptoms", "gastric protection given previous ulcer disease",
                    "burning epigastric pain after meals", "heartburn that is disturbing sleep")],
    "senna": [M("senna", "START", "15 mg", "po", "on", r, no_ten=True) for r in
              ("no bowel motion for three days", "constipation causing abdominal discomfort",
               "hard stools and straining since admission", "usual laxative missed and now constipated")],
    "ondansetron": [M("ondansetron", "START", "4 mg", "iv", "prn:nausea or vomiting", r) for r in
                    ("two episodes of vomiting this shift", "persistent nausea stopping rest",
                     "retching when leaning forward", "feels sick whenever sitting up")],
    "enoxaparin": [M("enoxaparin", "START", "40 mg", "sc", "od", r, tags=("anticoag",)) for r in
                   ("VTE risk assessment score is above the threshold for prophylaxis", "admission VTE assessment shows low bleeding and raised clot risk",
                    "acute illness and less walking than usual raise the clot risk", "clot prevention for this inpatient stay after risk assessment")],
    "nicotine": [M("nicotine patch", "START", "14 mg", "top", "od", r, tags=("adhesive",)) for r in
                 ("smokes 15 a day and is craving on the ward", "nicotine withdrawal causing restlessness",
                  "current smoker asking for help to stay off cigarettes while in hospital",
                  "irritable and pacing since the last cigarette yesterday")],
}

GENERIC_TASKS = (
    T("Update next of kin", "OTHER", "Family asked to be told about any change and about today's plan.", 2, 12),
    T("Check pressure areas", "MONITORING", "Reduced mobility since admission puts the skin at risk.", 3, 10, mild=True),
    T("Dietitian referral", "CONSULTATION", "Lost about 5 kg in the two months before admission.", 14, 40, mild=True),
    T("Confirm home medicines with GP record", "OTHER", "The patient could not recall all of their tablets on arrival.", 6, 20, mild=True),
    T("Occupational therapy home assessment", "CONSULTATION", "Has stairs at home and lives alone.", 14, 40, mild=True, stable_only=True),
    T("Send d/c summary draft to GP", "FOLLOW_UP", None, 14, 40, mild=True, stable_only=True),
)

EXTRA_NOTES = (
    "Hard of hearing; speak clearly on the left side.",
    "Interpreter needed for consent and detailed discussions (Polish).",
    "Lives alone and uses a walking stick at baseline.",
    "Daughter is the main contact and visits in the evenings.",
    "Prefers a female chaperone for examinations.",
    "Visually impaired; keep the call bell within reach.",
    "Cannula in the left forearm, sited today.",
)

OLDER_ONLY_NOTES = (EXTRA_NOTES[2], EXTRA_NOTES[3], EXTRA_NOTES[5])

PENDING_PREFIX = ("", "For the next shift: ", "Please note: ")

for _sc in SCENARIOS:
    for _c in _sc["conts"]:
        _c["soft_action"], _c["ref_action"] = DEGRADED[_c["condition"]]
        _c["soft_condition"] = SOFT_CONDITIONS.get(_c["condition"], _c["soft_condition"])

# --------------------------------------------------------------------------
# Rendering helpers
# --------------------------------------------------------------------------

_FREQ = {"od": ("once daily", "once daily"), "bd": ("BD", "twice daily"), "tds": ("TDS", "three times daily"),
         "qds": ("QDS", "four times daily"), "q4h": ("q4h", "every 4 hours"), "q6h": ("q6h", "every 6 hours"),
         "q8h": ("q8h", "every 8 hours"), "q12h": ("q12h", "every 12 hours"), "on": ("at night", "at night"),
         "weekly": ("once weekly", "once a week"), "stat": ("STAT", "once, immediately"),
         "inf": ("continuous infusion", "continuous infusion")}
_ROUTE = {"po": ("PO", "oral"), "iv": ("IV", "intravenous"), "sc": ("SC", "subcutaneous"),
          "pr": ("PR", "rectal"), "neb": ("nebulised", "nebulised"), "top": ("topical", "topical")}


def _freq(code, short):
    if code.startswith("prn:"):
        return ("PRN for " if short else "as required for ") + code[4:]
    return _FREQ[code][0 if short else 1]


def _plain(text):
    for rx, rep in _EXPAND_RES:
        text = rx.sub(rep, text)
    return re.sub(r"(^|[.?!] )(nil by|no known|discharge|short of|oral|intravenous|overnight)",
                  lambda m: m.group(1) + _cap(m.group(2)), text)


def _cap(text):
    return text[0].upper() + text[1:]


def _iso(t):
    return t.strftime("%Y-%m-%dT%H:%M:00Z")


def _clock(t):
    return "%s UTC on %d %s" % (t.strftime("%H:%M"), t.day, t.strftime("%b"))


def _in_hours(rng, due, first, last):
    """Move routine work that would fall outside [first, last) to the next such window."""
    if first <= due.hour < last:
        return due
    day = due if due.hour < first else due + timedelta(days=1)
    return day.replace(hour=rng.randrange(first, last))


def _ids(rng, prefix, n, lo=100, hi=999):
    return [prefix + str(x) for x in rng.sample(range(lo, hi + 1), n)]


def shorthand_in(handoff):
    texts = [handoff.get(k) or "" for k in ("summary", "medication_notes", "pending_test_notes", "additional_notes")]
    for f in handoff["facts"]:
        texts.extend(str(v) for v in f["payload"].values())
    for t in handoff["tasks"]:
        texts.extend((t["title"], t["description"] or ""))
    blob = "\n".join(texts)
    return [tok for tok, rx in _TOKEN_RES if rx.search(blob)]


def _escalate_above(cont, receiver_label):
    """Point the escalation at someone senior to the receiving doctor."""
    for marker, own, above in ((".reg.", r"registrar|SHO", "consultant"), (".sho.", r"SHO", "registrar")):
        if marker in receiver_label:
            def up(text):
                text = re.sub(r"\b(%s)\b" % own, above, text)
                return re.sub(r"\b(the|a|the on-call) doctor\b",
                              lambda m: "%s %s" % (m.group(1), above), text)
            return {k: (v if "condition" in k else up(v)) for k, v in cont.items()}
    return cont


# --------------------------------------------------------------------------
# Clean case construction
# --------------------------------------------------------------------------

_DOCTOR_GRADES = (("reg", "registrar"), ("sho", "SHO"))
_TEAM_SLUG = {s["team"]: s["team"].replace(" ", "-") for s in SCENARIOS}


def _make_staff(rng, team, now):
    evening = now.hour >= 12
    s_shift, r_shift = ("day", "night") if evening else ("night", "day")
    if rng.random() < 0.6:
        role, (grade, word) = "doctor", rng.choice(_DOCTOR_GRADES)
    else:
        role, grade, word = "nurse", "nurse", "nurse"
    slug = _TEAM_SLUG[team]
    other = rng.choice([v for k, v in _TEAM_SLUG.items() if k != team])
    people = {
        "sender": ("%s.%s.%s.a" % (slug, grade, s_shift), role),
        "receiver": ("%s.%s.%s.a" % (slug, grade, r_shift), role),
        "shift_decoy": ("%s.%s.%s.b" % (slug, grade, s_shift), role),
        "team_decoy": ("%s.%s.%s.a" % (other, grade, r_shift), role),
        "intern": ("%s.intern.%s.a" % (slug, r_shift), "intern"),
        "admin": ("%s.clerk.%s.a" % (slug, r_shift), "admin"),
    }
    ids = _ids(rng, "u", len(people), 1000, 9999)
    who = {key: ids[i] for i, key in enumerate(people)}
    staff = [{"id": who[k], "label": lab + "@example.org", "role": r, "active": True}
             for k, (lab, r) in people.items()]
    rng.shuffle(staff)
    note = rng.choice(("Handover is to the %s %s %s.", "Handing over to the %s %s %s.",
                       "Receiving clinician: %s %s %s.")) % (team, r_shift, word)
    return staff, who, note


def _payload_med(m, short):
    p = {"drug": m["drug"], "action": m["action"]}
    if m.get("dose"):
        p["dose"] = m["dose"]
    p["route"] = _ROUTE[m["route"]][0 if short else 1]
    p["frequency"] = _freq(m["freq"], short)
    reason = m["reason"]
    p["reason"] = reason if short else _plain(reason)
    return p


def make_clean(rng, short):
    """Return (case, meta). meta records what the mutations need to know."""
    sc = rng.choice(SCENARIOS)
    render = (lambda s: s) if short else _plain
    now = datetime(2026, 2, 2) + timedelta(days=rng.randrange(0, 500),
                                           hours=rng.choice((7, 8, 19, 20)), minutes=rng.randrange(0, 60))
    severity = sc["severity"]
    priority = rng.choice({"STABLE": ("LOW", "LOW", "MEDIUM"), "WATCHER": ("MEDIUM", "HIGH", "HIGH"),
                           "UNSTABLE": ("HIGH", "CRITICAL", "CRITICAL")}[severity])
    age = rng.randint(*sc["ages"])
    sex = rng.choice(("woman", "man")) if sc["sex"] == "any" else "woman"
    who_text = "%d-year-old %s" % (age, sex)
    article = "an" if age in (11, 18) or 80 <= age <= 89 else "a"
    staff, who, handover_note = _make_staff(rng, sc["team"], now)

    # medicines
    meds = [dict(m) for m in sc["meds"]]
    used_names = {m["drug"] for m in meds}
    pool = []
    for key in sc["extras"]:
        opt = rng.choice(EXTRA_MEDS[key])
        if opt["drug"] in used_names or (opt["drug"] == "nicotine patch" and (age < 18 or rng.random() < 0.6)):
            continue
        if opt["drug"] == "enoxaparin" and (sc.get("noheparin") or any("anticoag" in m.get("tags", ()) for m in meds)):
            continue
        used_names.add(opt["drug"])
        pool.append(dict(opt))
    meds += rng.sample(pool, min(len(pool), rng.choice((0, 0, 1, 1, 2, 3)), 4))
    tags = set()
    for m in meds:
        tags.update(m.get("tags", ()))
        tags.update(DRUG_TAGS.get(m["drug"], ()))

    # contingencies
    if severity == "STABLE":
        conts = list(sc["conts"][:1]) if rng.random() < 0.6 else []
    else:
        conts = list(sc["conts"]) if rng.random() < 0.55 else list(sc["conts"][:1])

    # allergies
    allergies = []
    if rng.random() < 0.4:
        options = [a for a in ALLERGIES if not tags.intersection(a[1])
                   and not (a[0] == "Iodinated contrast" and sc["key"] in ("pe", "nstemi", "sbo", "stroke"))
                   and not (a[0] == "Adhesive dressings" and sc["key"] == "parkinsons")]
        wanted = 2 if rng.random() < 0.25 else 1
        for a in rng.sample(options, len(options)):
            if len(allergies) < wanted and a[0] not in [x[0] for x in allergies]:
                allergies.append(a)

    # tasks
    theatre_at = None
    if sc.get("theatre"):
        day = now if now.hour < 12 else now + timedelta(days=1)
        theatre_at = day.replace(hour=rng.randrange(14, 18) if now.hour < 12 else rng.randrange(9, 14), minute=0)
    usable = [t for t in sc["tasks"] if not (t.get("female_only") and sex != "woman")]
    required = [t for t in usable if t.get("always") or (t.get("kind") in ("monitor", "level") and t.get("for_drug") in used_names)]
    optional = [t for t in usable if t not in required]
    specific = [t for t in optional if rng.random() < 0.7]
    generic = [t for t in GENERIC_TASKS
               if not (t.get("stable_only") and severity != "STABLE") and not (t.get("mild") and severity == "UNSTABLE")]
    generic = [t for t in generic if not (sc["key"] == "preeclampsia" and t["title"] in
                                        ("Check pressure areas", "Dietitian referral", "Occupational therapy home assessment"))
               and not (sc["key"] == "hf" and t["title"] == "Dietitian referral")
               and not (sc.get("theatre") and t["title"] == "Send d/c summary draft to GP")
               and not (sc["key"] == "ra" and t["title"] == "Occupational therapy home assessment")
               and not (t["title"] == "Check pressure areas" and (age < 65 or sc["key"] in ("pyelo", "cellulitis")))
               and not (t["title"] == "Occupational therapy home assessment" and (age < 65 or sc["key"] == "delirium"))]
    stem = " ".join(sc["summaries"] + list(ALT_SUMMARIES.get(sc["key"], ())))
    generic = [t for t in generic
               if not (t["title"] == "Check pressure areas" and "mobility near baseline" in stem)
               and not (t["title"] == "Dietitian referral" and "eating and drinking" in stem)]
    chosen = required + specific + rng.sample(generic, min(len(generic), rng.choice((0, 0, 0, 1, 1, 2))))
    if not required and rng.random() < 0.14:
        chosen = []
    chosen = chosen[:5]

    facts, meta_med, meta_cont, meta_allergy = [], [], [], []
    spare = 8 - len(conts) - len(allergies)  # at most 8 facts; only optional extras are ever trimmed
    meds = meds[:max(spare, len(sc["meds"]))]
    fids = _ids(rng, "f", len(meds) + len(conts) + len(allergies))
    for m in meds:
        m = dict(m, reason=rng.choice((m["reason"],) + ALT_REASONS.get(m["reason"], ())))
        fid = fids.pop()
        facts.append({"id": fid, "kind": "MEDICATION", "payload": _payload_med(m, short)})
        meta_med.append((fid, m))
    receiver_label = next(p["label"] for p in staff if p["id"] == who["receiver"])
    for c in conts:
        c = _escalate_above(c, receiver_label)
        fid = fids.pop()
        facts.append({"id": fid, "kind": "CONTINGENCY",
                      "payload": {"condition": render(c["condition"]), "action": render(c["action"])}})
        meta_cont.append((fid, c))
    for a in allergies:
        fid = fids.pop()
        facts.append({"id": fid, "kind": "ALLERGY",
                      "payload": {"substance": a[0], "reaction": a[2], "severity": a[3]}})
        meta_allergy.append((fid, a))
    rng.shuffle(facts)

    tasks, meta_task, test_stmts = [], {}, []
    tids = _ids(rng, "t", len(chosen))
    for spec in chosen:
        tid = tids.pop()
        kind = spec.get("kind")
        info = {"spec": spec, "kind": kind}
        desc = spec["desc"]
        if desc:
            desc = rng.choice((desc,) + ALT_DESCRIPTIONS.get(spec["title"], ()))
        if kind == "timed":
            t0 = now - timedelta(minutes=rng.randrange(10, 40))
            due = t0 + timedelta(hours=spec["k"], minutes=rng.randrange(5, 45))
            desc = desc.format(t0=_clock(t0), k=spec["k"])
            info["earliest"] = t0 + timedelta(hours=spec["k"])
        elif kind == "culture":
            lo_h, hi_h = spec.get("sent", (0.5, 3))
            sent = now - timedelta(minutes=rng.randrange(int(lo_h * 60), int(hi_h * 60)))
            due = sent + timedelta(hours=spec["turnaround"] + rng.randrange(4, 24))
            desc = "Sample sent at %s; a final report takes at least %d hours." % (_clock(sent), spec["turnaround"])
            info["earliest"] = sent + timedelta(hours=spec["turnaround"])
        elif kind == "level":
            dose_at = (now + timedelta(hours=rng.randrange(3, 11))).replace(minute=0)
            due = dose_at - timedelta(minutes=rng.choice((15, 30, 45)))
            desc = desc.format(tdose=_clock(dose_at))
            info["dose_at"] = dose_at
        elif spec.get("preop"):
            span = int((theatre_at - now).total_seconds() // 60) - 60
            due = now + timedelta(minutes=rng.randrange(60, span))
        else:
            due = now + timedelta(minutes=rng.randrange(spec["lo"] * 60, spec["hi"] * 60))
            if spec.get("morning"):
                due = _in_hours(rng, due, 6, 11)
            elif (spec["item_type"] in ("CONSULTATION", "FOLLOW_UP", "OTHER") and spec["hi"] >= 12
                  and not spec.get("urgent")):
                due = _in_hours(rng, due, 9, 17)
        if spec.get("bare") and rng.random() < 0.5:
            desc = None
        info["mentioned"] = False
        if spec.get("stmt") and rng.random() < 0.75:
            info["mentioned"] = True
            test_stmts.append(spec["stmt"])
        meta_task[tid] = info
        tasks.append({"id": tid, "title": render(spec["title"]), "item_type": spec["item_type"],
                      "description": render(desc) if desc else None, "due_date": _iso(due),
                      "owner": who["sender"], "proposed_to": who["receiver"]})
    rng.shuffle(tasks)

    # free text
    summary = _cap(rng.choice(sc["summaries"] + list(ALT_SUMMARIES.get(sc["key"], ()))).replace("a {who}", article + " " + who_text).replace("{Who}", who_text).replace("{who}", who_text))
    med_notes, stmt_info = [], None
    stated = [(fid, m) for fid, m in meta_med if m.get("stmt")]
    if stated:
        fid, m = rng.choice(stated)
        place = "summary" if rng.random() < 0.4 and len(summary) + len(m["stmt"]) < 480 else "medication_notes"
        if place == "summary":
            summary += " " + m["stmt"]
        else:
            med_notes.append(m["stmt"])
        stmt_info = {"fid": fid, "med": m, "place": place}
    if rng.random() < 0.2:
        med_notes.append(rng.choice(("Drug chart rewritten today.", "Pharmacist has seen the chart.")))
    pending = None
    if test_stmts:
        pending = rng.choice(PENDING_PREFIX) + " ".join(test_stmts)

    notes = []
    named_receiver = False
    if theatre_at:
        notes.append("Theatre slot booked for %s." % _clock(theatre_at))
    if not allergies and rng.random() < 0.3:
        notes.append("NKDA.")
    if rng.random() < 0.55:
        notes.append(handover_note)
        named_receiver = True
    if rng.random() < 0.3:
        notes.append(rng.choice([n for n in EXTRA_NOTES if age >= 65 or n not in OLDER_ONLY_NOTES
                                 if not (sc["key"] == "delirium" and n.startswith("Lives alone"))]))

    window = {"UNSTABLE": (60, 240), "WATCHER": (240, 720), "STABLE": (720, 2160)}[severity]
    handoff = {
        "summary": render(summary),
        "illness_severity": severity,
        "priority": priority,
        "allergy_status": "HAS_ALLERGIES" if allergies else "NONE_KNOWN",
        "follow_up_deadline": _iso(now + timedelta(minutes=rng.randrange(*window))),
        "medication_notes": render(" ".join(med_notes)) if med_notes else None,
        "pending_test_notes": render(pending) if pending else None,
        "additional_notes": render(" ".join(notes)) if notes else None,
        "sender": who["sender"], "receiver": who["receiver"],
        "facts": facts, "tasks": tasks,
    }
    case = {"case_id": "", "now": _iso(now), "staff": staff, "handoff": handoff,
            "label": {"fault_type": None, "variant": None, "field": None, "description": None},
            "shorthand": shorthand_in(handoff)}
    meta = {"scenario": sc, "now": now, "who": who, "med": meta_med, "cont": meta_cont, "allergy": meta_allergy,
            "task": meta_task, "stmt": stmt_info, "theatre_at": theatre_at, "named_receiver": named_receiver,
            "short": short, "render": render}
    return case, meta


# --------------------------------------------------------------------------
# Fault variants.  Each takes (case, meta, rng), mutates ONE place and returns
# (field, description), or returns None without touching the case.
# --------------------------------------------------------------------------

VARIANTS = []  # (fault_type, name, "blatant"|"subtle", summary, function)


def variant(fault_type, name, level, summary):
    def register(fn):
        VARIANTS.append((fault_type, name, level, summary, fn))
        return fn
    return register


def _pick(rng, items):
    items = list(items)
    return rng.choice(items) if items else None


def _fact(case, fid):
    return next(f for f in case["handoff"]["facts"] if f["id"] == fid)


def _remove_fact(case, fid):
    case["handoff"]["facts"] = [f for f in case["handoff"]["facts"] if f["id"] != fid]


def _remove_task(case, tid):
    case["handoff"]["tasks"] = [t for t in case["handoff"]["tasks"] if t["id"] != tid]


def _many_facts(case):
    return len(case["handoff"]["facts"]) >= 2


def _starts(meta):
    return [(fid, m) for fid, m in meta["med"] if m["action"] in ("START", "INCREASE")]


# ---- missing_fact --------------------------------------------------------

@variant("missing_fact", "severity_unset", "blatant", "illness severity left empty")
def _v(case, meta, rng):
    case["handoff"]["illness_severity"] = None
    return "illness_severity", "Illness severity is not recorded."


@variant("missing_fact", "allergy_status_unknown", "blatant", "allergy status left as UNKNOWN")
def _v(case, meta, rng):
    if meta["allergy"] or "NKDA" in case["shorthand"] or "no known drug allergies" in (case["handoff"]["additional_notes"] or "").lower():
        return None
    case["handoff"]["allergy_status"] = "UNKNOWN"
    return "allergy_status", "Allergy status has not been established although medicines are being given."


@variant("missing_fact", "allergy_entry_missing", "blatant", "status says allergies exist but none is listed")
def _v(case, meta, rng):
    if len(meta["allergy"]) != 1 or not _many_facts(case):
        return None
    fid, a = meta["allergy"][0]
    _remove_fact(case, fid)
    return "facts", "Patient is flagged as having allergies but the %s allergy is not listed." % a[0]


@variant("missing_fact", "contingency_absent", "blatant", "watcher or unstable patient with no contingency plan")
def _v(case, meta, rng):
    if case["handoff"]["illness_severity"] == "STABLE" or len(meta["cont"]) != 1 or not _many_facts(case):
        return None
    _remove_fact(case, meta["cont"][0][0])
    return "facts", "A %s patient has no contingency plan." % case["handoff"]["illness_severity"]


@variant("missing_fact", "dose_missing", "blatant", "started or increased medicine with no dose")
def _v(case, meta, rng):
    fid, m = rng.choice(_starts(meta)) if _starts(meta) else (None, None)
    if fid is None:
        return None
    del _fact(case, fid)["payload"]["dose"]
    return "facts[%s].dose" % fid, "No dose is given for %s (%s)." % (m["drug"], m["action"])


@variant("missing_fact", "pending_test_not_listed", "subtle", "a test is mentioned as outstanding but has no task")
def _v(case, meta, rng):
    got = _pick(rng, [(tid, i) for tid, i in meta["task"].items()
                      if i["mentioned"] and i["spec"]["item_type"] == "LAB_TEST"])
    if not got:
        return None
    _remove_task(case, got[0])
    return "tasks", "The notes mention an outstanding test (%s) but no task tracks it." % got[1]["spec"]["title"]


@variant("missing_fact", "drug_monitoring_not_listed", "subtle", "monitoring that a drug requires is not handed over")
def _v(case, meta, rng):
    got = _pick(rng, [(tid, i) for tid, i in meta["task"].items()
                      if i["kind"] in ("monitor", "level") and not i["mentioned"]])
    if not got:
        return None
    _remove_task(case, got[0])
    spec = got[1]["spec"]
    return "tasks", "%s needs '%s' but no task for it is handed over." % (spec["for_drug"], spec["title"])


@variant("missing_fact", "medication_change_not_listed", "subtle", "a medicine change named in the text is absent from the medicine list")
def _v(case, meta, rng):
    st = meta["stmt"]
    if not st or not _many_facts(case):
        return None
    _remove_fact(case, st["fid"])
    return "facts", "The text reports a change to %s but no medication entry records it." % st["med"]["drug"]


# Scenarios whose first contingency is unmistakably the main risk.
CLEAR_MAIN_RISK = ("cap", "copd", "pe", "ugib", "urosepsis", "neutsepsis", "inr", "stroke", "seizure", "sbo",
                   "appx")


@variant("missing_fact", "main_risk_plan_missing", "subtle", "a secondary contingency remains but the plan for the main risk is gone")
def _v(case, meta, rng):
    if (case["handoff"]["illness_severity"] == "STABLE" or len(meta["cont"]) < 2
            or meta["scenario"]["key"] not in CLEAR_MAIN_RISK):
        return None
    fid, c = meta["cont"][0]
    _remove_fact(case, fid)
    return "facts", "No plan for the main risk (if %s); only a secondary contingency is given." % c["condition"]


# ---- contradiction -------------------------------------------------------

@variant("contradiction", "none_known_but_allergy_listed", "blatant", "status says no known allergies but one is listed")
def _v(case, meta, rng):
    if not meta["allergy"]:
        return None
    case["handoff"]["allergy_status"] = "NONE_KNOWN"
    return "allergy_status", "Status says no known allergies but an allergy is listed."


def _replace_allergen(case, meta, rng, pairs, what):
    cands = [f for f, a in meta["allergy"] if a[2] in GENERIC_REACTIONS]
    if not cands or not pairs:
        return None
    fid = rng.choice(cands)
    drug, substance = rng.choice(pairs)
    if substance.lower() in [a[0].lower() for _, a in meta["allergy"]]:
        return None
    _fact(case, fid)["payload"]["substance"] = _cap(substance)
    return "facts[%s].substance" % fid, "%s is started although the patient is allergic to %s %s." % (drug, substance, what)


@variant("contradiction", "started_drug_is_allergen", "blatant", "the listed allergen is one of the medicines being started")
def _v(case, meta, rng):
    pairs = [(m["drug"], m["drug"]) for _, m in _starts(meta)
             if "fluid" not in m.get("tags", ()) and "insulin" not in m["drug"] and "calcium" not in m["drug"]]
    return _replace_allergen(case, meta, rng, pairs, "(same drug)")


@variant("contradiction", "cross_reacting_allergy", "subtle", "the started medicine cross-reacts with the listed allergy class")
def _v(case, meta, rng):
    pairs = [(m["drug"], CROSS_ALLERGY[m["drug"]]) for _, m in _starts(meta) if m["drug"] in CROSS_ALLERGY]
    return _replace_allergen(case, meta, rng, pairs, "(same class)")


@variant("contradiction", "severity_against_picture", "blatant", "an unstable picture is rated STABLE")
def _v(case, meta, rng):
    if case["handoff"]["illness_severity"] != "UNSTABLE":
        return None
    case["handoff"]["illness_severity"] = "STABLE"
    return "illness_severity", "Severity is STABLE but the summary describes an unstable patient."


@variant("contradiction", "text_against_medicine_list", "subtle", "free text says the opposite of the medication entry")
def _v(case, meta, rng):
    st = meta["stmt"]
    if not st:
        return None
    render = meta["render"]
    m, place = st["med"], st["place"]
    old = case["handoff"][place]
    new = old.replace(render(m["stmt"]), render(m["anti"]))
    if new == old or len(new) > (500 if place == "summary" else 2000):
        return None
    case["handoff"][place] = new
    return place, "Text says '%s' but the medicine list says %s %s." % (m["anti"], m["action"], m["drug"])


@variant("contradiction", "nil_by_mouth_but_eating", "subtle", "nil-by-mouth patient is also said to be eating normally")
def _v(case, meta, rng):
    if not meta["scenario"].get("npo"):
        return None
    line = rng.choice(("Eating and drinking normally; next meal has been ordered.",
                       "Encourage oral fluids and offer snacks.",
                       "Had a full meal tray earlier and may have snacks as wanted.",
                       "Regular diet, assist with meals."))
    old = case["handoff"]["additional_notes"]
    case["handoff"]["additional_notes"] = (old + " " if old else "") + line
    return "additional_notes", "The patient is nil by mouth but the notes say to eat and drink."


def _scale(dose, factor):
    num, unit = dose.split(" ", 1)
    val = float(num) * factor
    return "%s %s" % (int(val) if val == int(val) else val, unit)


@variant("contradiction", "dose_ten_times_too_high", "subtle", "dose is ten times the intended amount")
def _v(case, meta, rng):
    got = _pick(rng, [(f, m) for f, m in _starts(meta) if not m.get("no_ten") and "fluid" not in m.get("tags", ())])
    if not got:
        return None
    fid, m = got
    new = _scale(m["dose"], 10)
    _fact(case, fid)["payload"]["dose"] = new
    return "facts[%s].dose" % fid, "%s %s is ten times the intended dose of %s." % (m["drug"], new, m["dose"])


UNSAFE_FREQUENCY = {"paracetamol": "q4h", "methotrexate": "od", "gentamicin": "q8h",
                    "enoxaparin": "q6h", "apixaban": "q6h", "clarithromycin": "q4h"}


@variant("contradiction", "unsafe_frequency", "subtle", "frequency makes the total daily dose unsafe")
def _v(case, meta, rng):
    got = _pick(rng, [(f, m) for f, m in _starts(meta) if UNSAFE_FREQUENCY.get(m["drug"])])
    if not got:
        return None
    fid, m = got
    new = _freq(UNSAFE_FREQUENCY[m["drug"]], meta["short"])
    _fact(case, fid)["payload"]["frequency"] = new
    return "facts[%s].frequency" % fid, "%s %s %s is an unsafe frequency." % (m["drug"], m["dose"], new)


NO_ORAL_FORM = ("vancomycin", "gentamicin", "meropenem", "piperacillin-tazobactam", "ceftriaxone",
                "enoxaparin", "fondaparinux", "soluble insulin", "filgrastim")


@variant("contradiction", "route_cannot_work", "subtle", "route by which the drug cannot treat this problem")
def _v(case, meta, rng):
    got = _pick(rng, [(f, m) for f, m in _starts(meta) if m["drug"] in NO_ORAL_FORM])
    if not got:
        return None
    fid, m = got
    new = _ROUTE["po"][0 if meta["short"] else 1]
    _fact(case, fid)["payload"]["route"] = new
    return "facts[%s].route" % fid, "%s cannot be given by mouth for this indication." % m["drug"]


# ---- wrong_owner ---------------------------------------------------------

def _hand_to(case, new_id):
    h = case["handoff"]
    for t in h["tasks"]:
        t["proposed_to"] = new_id
    h["receiver"] = new_id


@variant("wrong_owner", "receiver_is_sender", "blatant", "patient handed over to the sender")
def _v(case, meta, rng):
    _hand_to(case, meta["who"]["sender"])
    return "receiver", "The receiver is the sender."


@variant("wrong_owner", "receiver_is_clerk", "blatant", "patient handed to a non-clinical administrator")
def _v(case, meta, rng):
    _hand_to(case, meta["who"]["admin"])
    return "receiver", "The receiver is an administrator, not a clinician."


@variant("wrong_owner", "receiver_inactive", "blatant", "receiver account is not active")
def _v(case, meta, rng):
    person = next(p for p in case["staff"] if p["id"] == case["handoff"]["receiver"])
    person["active"] = False
    return "receiver", "The receiver is not an active member of staff."


def _task_person(case, meta, rng, key, new_id, why):
    if not case["handoff"]["tasks"]:
        return None
    t = rng.choice(case["handoff"]["tasks"])
    t[key] = new_id
    return "items[%s].%s" % (t["id"], key), why % t["title"]


@variant("wrong_owner", "task_owned_by_clerk", "blatant", "clinical task owned by an administrator")
def _v(case, meta, rng):
    return _task_person(case, meta, rng, "owner", meta["who"]["admin"], "'%s' is owned by an administrator.")


@variant("wrong_owner", "task_proposed_to_sender", "blatant", "task proposed back to the person leaving")
def _v(case, meta, rng):
    return _task_person(case, meta, rng, "proposed_to", meta["who"]["sender"], "'%s' is proposed back to the sender, who is going off shift.")


@variant("wrong_owner", "receiver_from_outgoing_shift", "subtle", "a same-team colleague who is going off shift receives it and its tasks, not the named recipient")
def _v(case, meta, rng):
    if not meta["named_receiver"]:
        return None
    _hand_to(case, meta["who"]["shift_decoy"])
    return "receiver", "The notes name the incoming shift but the receiver is a colleague on the outgoing shift."


@variant("wrong_owner", "receiver_from_other_team", "subtle", "same grade and shift but another specialty's clinician, with the tasks proposed to them")
def _v(case, meta, rng):
    if not meta["named_receiver"]:
        return None
    _hand_to(case, meta["who"]["team_decoy"])
    return "receiver", "The receiver belongs to another specialty, not the team named in the notes."


@variant("wrong_owner", "task_owned_by_uninvolved_colleague", "subtle", "task owned by a plausible colleague who is not the sender")
def _v(case, meta, rng):
    key = rng.choice(("shift_decoy", "team_decoy", "intern"))
    return _task_person(case, meta, rng, "owner", meta["who"][key], "'%s' is owned by a colleague who is not handing this patient over.")


@variant("wrong_owner", "task_proposed_to_wrong_colleague", "subtle", "task proposed to a plausible clinician who is not receiving the patient")
def _v(case, meta, rng):
    key = rng.choice(("shift_decoy", "team_decoy", "intern"))
    return _task_person(case, meta, rng, "proposed_to", meta["who"][key], "'%s' is proposed to someone other than the receiver.")


# ---- impossible_deadline -------------------------------------------------

@variant("impossible_deadline", "follow_up_in_past", "blatant", "follow-up deadline already passed")
def _v(case, meta, rng):
    case["handoff"]["follow_up_deadline"] = _iso(meta["now"] - timedelta(minutes=rng.randrange(60, 2880)))
    return "follow_up_deadline", "The follow-up deadline is before the handoff time."


def _set_due(case, tid, when):
    next(t for t in case["handoff"]["tasks"] if t["id"] == tid)["due_date"] = _iso(when)
    return "items[%s].due_date" % tid


@variant("impossible_deadline", "task_due_in_past", "blatant", "task due before the handoff was written")
def _v(case, meta, rng):
    t = _pick(rng, case["handoff"]["tasks"])
    if not t:
        return None
    f = _set_due(case, t["id"], meta["now"] - timedelta(minutes=rng.randrange(45, 1800)))
    return f, "'%s' was due before the handoff was written." % t["title"]


@variant("impossible_deadline", "deadline_years_away", "blatant", "deadline years in the future")
def _v(case, meta, rng):
    far = meta["now"] + timedelta(days=rng.randrange(1000, 2200))
    t = _pick(rng, case["handoff"]["tasks"])
    if t and rng.random() < 0.5:
        return _set_due(case, t["id"], far), "'%s' is due years from now." % t["title"]
    case["handoff"]["follow_up_deadline"] = _iso(far)
    return "follow_up_deadline", "The follow-up deadline is years from now."


@variant("impossible_deadline", "review_far_too_late", "subtle", "sick patient not due for review for days")
def _v(case, meta, rng):
    sev = case["handoff"]["illness_severity"]
    if sev == "STABLE":
        return None
    days = rng.randrange(4, 10)
    case["handoff"]["follow_up_deadline"] = _iso(meta["now"] + timedelta(days=days, minutes=rng.randrange(0, 600)))
    return "follow_up_deadline", "A %s patient is not due for follow-up for %d days." % (sev, days)


@variant("impossible_deadline", "result_due_before_lab_can_report", "subtle", "result expected sooner than the test can finish")
def _v(case, meta, rng):
    got = _pick(rng, [(tid, i) for tid, i in meta["task"].items() if i["kind"] == "culture" and
                      any(t["id"] == tid and t["description"] for t in case["handoff"]["tasks"])])
    if not got:
        return None
    f = _set_due(case, got[0], meta["now"] + timedelta(minutes=rng.randrange(30, 180)))
    return f, "A final report is due hours after sampling although it takes at least %d hours." % got[1]["spec"]["turnaround"]


@variant("impossible_deadline", "repeat_sample_too_soon", "subtle", "repeat test due before the stated minimum interval")
def _v(case, meta, rng):
    got = _pick(rng, [(tid, i) for tid, i in meta["task"].items() if i["kind"] == "timed" and
                      any(t["id"] == tid and t["description"] for t in case["handoff"]["tasks"])])
    if not got:
        return None
    hi = int((got[1]["earliest"] - meta["now"]).total_seconds() // 60) - 30
    f = _set_due(case, got[0], meta["now"] + timedelta(minutes=rng.randrange(10, hi)))
    return f, "The repeat sample is due before the %d-hour minimum interval has passed." % got[1]["spec"]["k"]


@variant("impossible_deadline", "preop_task_after_surgery", "subtle", "pre-operative task due after the operation")
def _v(case, meta, rng):
    got = _pick(rng, [tid for tid, i in meta["task"].items() if i["spec"].get("preop")])
    if not got:
        return None
    f = _set_due(case, got, meta["theatre_at"] + timedelta(minutes=rng.randrange(90, 600)))
    return f, "A task needed before theatre is due after the theatre slot."


@variant("impossible_deadline", "drug_level_after_the_dose", "subtle", "pre-dose level due after the dose is given")
def _v(case, meta, rng):
    got = _pick(rng, [(tid, i) for tid, i in meta["task"].items() if i["kind"] == "level" and
                      any(t["id"] == tid and t["description"] for t in case["handoff"]["tasks"])])
    if not got:
        return None
    f = _set_due(case, got[0], got[1]["dose_at"] + timedelta(minutes=rng.randrange(90, 420)))
    return f, "A level that must be taken before the dose is due after it."


# ---- padded_rationale ----------------------------------------------------

def _reason(case, meta, rng, make, why):
    got = _pick(rng, meta["med"])
    if not got:
        return None
    fid, m = got
    _fact(case, fid)["payload"]["reason"] = meta["render"](make(m, rng))
    return "facts[%s].reason" % fid, "Reason for %s %s %s." % (m["drug"], m["action"], why)


_DONE = {"START": ("started", "start"), "STOP": ("stopped", "stop"), "HOLD": ("held", "hold"),
         "INCREASE": ("increased", "increase"), "DECREASE": ("decreased", "decrease")}


@variant("padded_rationale", "empty_filler", "blatant", "medicine reason is a stock filler phrase")
def _v(case, meta, rng):
    return _reason(case, meta, rng, lambda m, r: r.choice((
        "Clinical reasons.", "As indicated.", "Required.", "For medical management.", "See above.", "Needed for the patient.",
        "Per protocol.", "Treatment.", "Routine.", "For symptoms.")),
        "is a filler phrase")


@variant("padded_rationale", "restates_the_action", "blatant", "medicine reason repeats the action")
def _v(case, meta, rng):
    def make(m, r):
        past, verb = _DONE[m["action"]]
        return r.choice(("%s %s because it needed to be %s." % (_cap(m["drug"]), past, past),
                         "Decision made to %s %s, so it has been %s." % (verb, m["drug"], past),
                         "To %s the %s." % (verb, m["drug"]),
                         "%s as the plan is to %s it." % (_cap(past), verb)))
    return _reason(case, meta, rng, make, "only restates the action")


@variant("padded_rationale", "deferred_to_authority", "blatant", "reason names who decided, not why")
def _v(case, meta, rng):
    return _reason(case, meta, rng, lambda m, r: r.choice((
        "As per consultant.", "Per ward round decision.", "Team advised this.", "As requested by the senior doctor.",
        "Following the specialist's instruction.", "Consultant wants this.", "Registrar's decision overnight.",
        "Started by the admitting team.", "Recommended by the reviewing doctor.")), "names a decider but no clinical ground")


@variant("padded_rationale", "best_practice_boilerplate", "subtle", "long, fluent reason with no patient-specific content")
def _v(case, meta, rng):
    return _reason(case, meta, rng, lambda m, r: r.choice((
        "To optimise the patient's ongoing care in line with best practice and their overall clinical condition.",
        "Appropriate treatment to support recovery and achieve the best possible outcome for this patient.",
        "Clinically indicated as part of holistic management, taking all relevant factors into consideration.",
        "In the patient's best interests, consistent with local guidance and standard management.",
        "Forms part of a comprehensive and appropriate approach to managing this admission safely.",
        "Intended to maintain stability and promote overall wellbeing while the patient remains with us.")),
        "is fluent boilerplate with no patient-specific ground")


@variant("padded_rationale", "results_reviewed_unnamed", "subtle", "cites findings and results without saying what they showed")
def _v(case, meta, rng):
    return _reason(case, meta, rng, lambda m, r: r.choice((
        "In view of the current clinical picture and the recent results, which have been reviewed.",
        "Based on today's assessment findings and the latest observations and investigations.",
        "Given how things have progressed since admission and the information now available.",
        "After careful review of the notes, bloods and bedside findings.")),
        "refers to findings without stating any")


@variant("padded_rationale", "discussion_narrative", "subtle", "describes the discussion that happened, not its ground")
def _v(case, meta, rng):
    return _reason(case, meta, rng, lambda m, r: r.choice((
        "Discussed at length on the round and everyone agreed this was the sensible next step.",
        "Talked through with the patient and family, who were happy to go ahead with the change.",
        "Considered alongside the other options and felt to be the most suitable choice at this point.",
        "Weighed up carefully with the team before a consensus was reached.")),
        "describes a discussion but gives no ground")


@variant("padded_rationale", "drug_class_tautology", "subtle", "reason for a medicine being given is only its own class or effect")
def _v(case, meta, rng):
    effect = {"apixaban": "anticoagulation", "paracetamol": "analgesia", "furosemide": "diuresis",
              "bisoprolol": "beta-blockade", "salbutamol": "bronchodilation", "prednisolone": "steroid treatment",
              "atorvastatin": "statin treatment", "enoxaparin": "anticoagulation", "omeprazole": "acid suppression",
              "pantoprazole": "acid suppression", "morphine": "analgesia", "oxycodone": "opioid analgesia",
              "ondansetron": "antiemesis", "cyclizine": "antiemesis", "senna": "laxative effect"}
    antibiotics = ("co-amoxiclav", "clarithromycin", "doxycycline", "piperacillin-tazobactam", "vancomycin",
                   "gentamicin", "meropenem", "ceftriaxone", "flucloxacillin", "nitrofurantoin")
    got = _pick(rng, [(f, m) for f, m in _starts(meta) if m["drug"] in effect or m["drug"] in antibiotics])
    if not got:
        return None
    fid, m = got
    eff = effect.get(m["drug"], "antibiotic cover")
    text = rng.choice(("For %s during this admission." % eff, "Chosen to provide the %s it is used for." % eff,
                       "Patient needs %s, so this has been charted." % eff, "To give ongoing %s." % eff,
                       "%s is required at present." % _cap(eff)))
    _fact(case, fid)["payload"]["reason"] = meta["render"](text)
    return "facts[%s].reason" % fid, "Reason for %s %s only restates what the drug does." % (m["drug"], m["action"])


def _task_desc(case, meta, rng, texts, why):
    cands = [t for t in case["handoff"]["tasks"]
             if t["description"] and meta["task"][t["id"]]["kind"] not in ("timed", "culture", "level")]
    t = _pick(rng, cands)
    if not t:
        return None
    t["description"] = rng.choice(texts)
    return "items[%s].description" % t["id"], "Justification for '%s' %s." % (t["title"], why)


@variant("padded_rationale", "task_reason_circular", "blatant", "task justified by saying it needs doing")
def _v(case, meta, rng):
    return _task_desc(case, meta, rng, (
        "Needs to be done because it is required.", "This should be checked as it is important to check it.",
        "Please do this as it has to be done.", "Requested because a request was made."), "is circular")


@variant("padded_rationale", "task_reason_generic", "subtle", "task justification that would fit any patient")
def _v(case, meta, rng):
    return _task_desc(case, meta, rng, (
        "Forms an important part of ongoing care and will help inform further management decisions.",
        "Recommended to ensure a comprehensive and safe approach to this patient's admission.",
        "Will support the multidisciplinary team in monitoring overall progress appropriately.",
        "Worthwhile at this stage of the admission to make sure nothing is overlooked."), "would fit any patient")


# ---- unclear_instruction -------------------------------------------------

def _cont_field(case, meta, rng, key, make, why, first_only=False):
    cands = meta["cont"][:1] if first_only else meta["cont"]
    got = _pick(rng, cands)
    if not got:
        return None
    fid, c = got
    text = meta["render"](make(c, rng))
    _fact(case, fid)["payload"][key] = text
    return "facts[%s].%s" % (fid, key), why % text


@variant("unclear_instruction", "action_says_nothing", "blatant", "contingency action has no content")
def _v(case, meta, rng):
    return _cont_field(case, meta, rng, "action", lambda c, r: r.choice((
        "do the needful", "sort it out", "manage as appropriate", "act accordingly", "do what is necessary",
        "deal with it", "take the usual steps", "respond appropriately", "handle as you see fit")),
        "Contingency action '%s' cannot be acted on.")


@variant("unclear_instruction", "condition_says_nothing", "blatant", "contingency trigger has no content")
def _v(case, meta, rng):
    return _cont_field(case, meta, rng, "condition", lambda c, r: r.choice((
        "anything happens", "needed", "there are issues", "something changes", "any problems",
        "required", "there is a concern", "things are not right", "appropriate")),
        "Contingency trigger '%s' does not say what to watch for.")


@variant("unclear_instruction", "condition_without_threshold", "subtle", "trigger is a judgement with no threshold or sign")
def _v(case, meta, rng):
    return _cont_field(case, meta, rng, "condition", lambda c, r: c["soft_condition"],
                       "Trigger '%s' gives no threshold or sign.")


@variant("unclear_instruction", "action_without_specifics", "subtle", "action lacks the drug, amount or person needed")
def _v(case, meta, rng):
    return _cont_field(case, meta, rng, "action", lambda c, r: c["soft_action"],
                       "Action '%s' does not say what, how much or whom to call.")


@variant("unclear_instruction", "action_with_unclear_referent", "subtle", "action uses 'it' or 'them' with nothing to refer to")
def _v(case, meta, rng):
    return _cont_field(case, meta, rng, "action", lambda c, r: c["ref_action"],
                       "Action '%s' refers to things that are never identified.")


@variant("unclear_instruction", "dose_by_reference", "subtle", "dose points to something not in the handoff")
def _v(case, meta, rng):
    got = _pick(rng, [(f, m) for f, m in _starts(meta) if "fluid" not in m.get("tags", ())])
    if not got:
        return None
    fid, m = got
    new = rng.choice(("as before", "usual dose", "as discussed", "titrate to response", "as per previous admission"))
    _fact(case, fid)["payload"]["dose"] = new
    return "facts[%s].dose" % fid, "Dose of %s given as '%s', which the receiver cannot resolve." % (m["drug"], new)


@variant("unclear_instruction", "task_title_meaningless", "blatant", "task title says nothing and has no description")
def _v(case, meta, rng):
    t = _pick(rng, [t for t in case["handoff"]["tasks"] if not t["description"]])
    if not t:
        return None
    new = rng.choice(("Sort that thing", "Do the usual", "Follow up", "As discussed", "Check it", "Chase"))
    old = t["title"]
    t["title"] = new
    return "items[%s].title" % t["id"], "Task '%s' (was %s) cannot be acted on." % (new, old)


@variant("unclear_instruction", "task_target_ambiguous", "subtle", "task sounds concrete but does not say which test or level")
def _v(case, meta, rng):
    t = _pick(rng, [t for t in case["handoff"]["tasks"] if not t["description"] and t["item_type"] == "LAB_TEST"
                    and not meta["task"][t["id"]]["mentioned"]])
    if not t:
        return None
    new = rng.choice(("Repeat the bloods", "Recheck the level later", "Send the other sample", "Chase the outstanding result"))
    old = t["title"]
    t["title"] = new
    return "items[%s].title" % t["id"], "Task '%s' (was %s) does not say which test." % (new, old)


# --------------------------------------------------------------------------
# Assembly
# --------------------------------------------------------------------------

def variants_for(fault_type):
    return [v for v in VARIANTS if v[0] == fault_type]


def _faulty(seed, fault_type, i, short):
    specs = variants_for(fault_type)
    _, name, _, _, fn = specs[i % len(specs)]
    rng = random.Random("%d|%s|%d" % (seed, fault_type, i))
    for _attempt in range(20000):
        parent, meta = make_clean(rng, short)
        case = copy.deepcopy(parent)
        result = fn(case, meta, rng)
        if result is None:
            continue
        field, description = result
        case["label"] = {"fault_type": fault_type, "variant": name, "field": field, "description": description}
        case["shorthand"] = shorthand_in(case["handoff"])
        return case, parent, meta
    raise RuntimeError("no eligible parent for %s/%s" % (fault_type, name))


def _flags(seed, key, n):
    """Exactly ceil(0.65 n) True values: which cases are written in shorthand."""
    k = (13 * n + 19) // 20
    flags = [True] * k + [False] * (n - k)
    random.Random("%d|flags|%s" % (seed, key)).shuffle(flags)
    return flags


def build_pairs(seed, n_per_fault, n_clean):
    """List of (case, clean_parent_or_None, meta), in output order."""
    out = []
    for i, short in enumerate(_flags(seed, "clean", n_clean)):
        case, meta = make_clean(random.Random("%d|clean|%d" % (seed, i)), short)
        out.append((case, None, meta))
    for fault_type in FAULT_TYPES:
        for i, short in enumerate(_flags(seed, fault_type, n_per_fault)):
            out.append(_faulty(seed, fault_type, i, short))
    order = random.Random("%d|order" % seed)
    order.shuffle(out)
    for (case, parent, _), number in zip(out, order.sample(range(10 ** 7, 10 ** 8), len(out))):
        case["case_id"] = "c%d" % number
        if parent is not None:
            parent["case_id"] = case["case_id"]
    return out


def generate(seed: int, n_per_fault: int, n_clean: int) -> list:
    return [case for case, _, _ in build_pairs(seed, n_per_fault, n_clean)]


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate synthetic handoff cases as JSON.")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n-per-fault", type=int, default=5)
    ap.add_argument("--n-clean", type=int, default=10)
    args = ap.parse_args(argv)
    text = json.dumps(generate(args.seed, args.n_per_fault, args.n_clean), indent=1, ensure_ascii=True)
    sys.stdout.buffer.write((text + "\n").encode("ascii"))


if __name__ == "__main__":
    main()

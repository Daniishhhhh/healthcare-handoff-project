"""Fixed synthetic pools for the wrong options of the receiver check. No patient data."""

DRUGS = (
    "Paracetamol", "Ibuprofen", "Amoxicillin", "Metformin", "Atorvastatin", "Amlodipine",
    "Lisinopril", "Omeprazole", "Salbutamol", "Warfarin", "Apixaban", "Enoxaparin",
    "Furosemide", "Spironolactone", "Bisoprolol", "Digoxin", "Amiodarone", "Ceftriaxone",
    "Vancomycin", "Gentamicin", "Metronidazole", "Azithromycin", "Doxycycline",
    "Prednisolone", "Hydrocortisone", "Insulin glargine", "Gliclazide", "Levothyroxine",
    "Morphine", "Oxycodone", "Tramadol", "Ondansetron", "Cyclizine", "Haloperidol",
    "Lorazepam", "Sertraline", "Levetiracetam", "Phenytoin", "Clopidogrel", "Ramipril",
    "Losartan", "Nitrofurantoin", "Lactulose", "Senna", "Tiotropium", "Allopurinol",
)

NON_DRUG_ALLERGENS = (
    "Latex", "Peanuts", "Shellfish", "Eggs", "Bee stings", "Adhesive tape", "Iodine contrast",
    "Soya", "Tree nuts", "Chlorhexidine",
)

REACTIONS = (
    "Rash", "Hives", "Anaphylaxis", "Angioedema", "Wheeze", "Nausea", "Vomiting",
    "Diarrhoea", "Itching", "Lip swelling", "Dizziness", "Headache", "Hypotension",
    "Stomach upset", "Flushing", "Shortness of breath", "Confusion", "Muscle pain",
    "Liver injury", "Kidney injury",
)

CONDITIONS = (
    "temperature above 38.5 C", "systolic BP below 90", "oxygen saturation below 90 percent",
    "heart rate above 130", "new chest pain", "urine output below 30 ml per hour",
    "blood glucose below 4 mmol/L", "new confusion", "a seizure occurs",
    "potassium above 6.0", "respiratory rate above 28", "haemoglobin below 70",
    "black stools appear", "pain score above 7", "persistent vomiting",
    "new limb weakness", "the wound starts oozing", "a fall occurs",
    "calf swelling develops", "the drain output turns bloody",
)

ACTIONS = (
    "take two sets of blood cultures", "give a 500 ml fluid bolus", "start oxygen and repeat obs",
    "record a 12-lead ECG", "call the medical registrar", "give oral glucose and recheck",
    "request an urgent chest X-ray", "insert a urinary catheter", "page the surgical team",
    "repeat the blood gas", "arrange a CT head", "hold anticoagulation and review",
    "crossmatch two units of blood", "increase observations to hourly",
    "keep nil by mouth and reassess", "give an antiemetic and review",
    "apply a pressure dressing", "escalate to the critical care outreach team",
    "send a urine culture", "arrange a leg ultrasound",
)

TESTS = (
    "Full blood count", "Serum potassium", "Serum sodium", "Renal function panel",
    "Liver function tests", "C-reactive protein", "Blood cultures", "Urine culture",
    "Chest X-ray", "CT head", "12-lead ECG", "Troponin level", "Arterial blood gas",
    "Coagulation screen", "INR check", "HbA1c", "Thyroid function", "Lactate level",
    "D-dimer", "Magnesium level", "Vancomycin trough level", "Echocardiogram",
    "Abdominal ultrasound", "Sputum culture", "Group and save",
)

# (shorthand, words). Entries of one tuple mean the same thing.
ROUTES = (
    ("PO", "oral"), ("IV", "intravenous"), ("SC", "subcutaneous"), ("IM", "intramuscular"),
    ("INH", "inhaled"), ("TOP", "topical"), ("SL", "sublingual"), ("PR", "rectal"),
    ("TD", "transdermal"), ("NG", "nasogastric"),
)

FREQUENCIES = (
    ("OD", "once daily"), ("BD", "twice daily"), ("TDS", "three times daily"),
    ("QDS", "four times daily"), ("ON", "at night"), ("q4h", "every 4 hours"),
    ("q6h", "every 6 hours"), ("q8h", "every 8 hours"), ("PRN", "as needed"),
    ("STAT", "immediately once"), ("weekly", "once a week"),
)

# other spellings of the entries above
FREQUENCY_SPELLINGS = {
    "daily": "OD", "qd": "OD", "bid": "BD", "q12h": "BD", "every 12 hours": "BD",
    "tid": "TDS", "qid": "QDS", "nocte": "ON",
}
ROUTE_SPELLINGS = {"by mouth": "PO", "inhalation": "INH", "s/c": "SC"}

# names or classes that must be treated as "also true" for one another
CONCEPT_GROUPS = (
    ("paracetamol", "acetaminophen", "tylenol", "co-codamol"),
    ("penicillin", "amoxicillin", "ampicillin", "flucloxacillin", "co-amoxiclav", "augmentin"),
    ("nsaid", "ibuprofen", "naproxen", "diclofenac", "aspirin", "acetylsalicylic acid"),
    ("cephalosporin", "ceftriaxone", "cefuroxime", "cefalexin"),
    ("opioid", "opiate", "morphine", "oxycodone", "tramadol", "codeine", "fentanyl"),
    ("furosemide", "frusemide"),
    ("salbutamol", "albuterol"),
    ("temperature", "fever", "febrile", "pyrexia"),
    ("bp", "blood pressure", "hypotension"),
    ("saturation", "saturations", "spo2", "sats", "oxygen", "hypoxia"),
    ("heart rate", "tachycardia", "pulse"),
    ("glucose", "sugar", "hypoglycaemia"),
    ("fbc", "full blood count", "cbc", "haemoglobin", "hemoglobin"),
    ("potassium", "k+", "u&e", "urea and electrolytes", "renal function", "sodium"),
    ("crp", "c-reactive protein"),
    ("lft", "liver function"),
    ("ecg", "ekg", "electrocardiogram"),
    ("inr", "coagulation", "clotting"),
    ("cxr", "chest x-ray", "chest radiograph"),
    ("rash", "hives", "urticaria", "itching", "flushing"),
    ("wheeze", "shortness of breath", "breathlessness", "dyspnoea"),
    ("angioedema", "lip swelling", "anaphylaxis"),
    ("vomiting", "nausea", "stomach upset"),
    ("confusion", "delirium"),
)

STOPWORDS = frozenset(
    "a an and the of to in on at is are be if then or for with per new call give take "
    "above below review check level test tests serum blood patient occurs".split())

# wrong-only values used to make a fourth illness severity
EXTRA_SEVERITIES = ("Critical", "Guarded", "Improving")

DOSE_LADDERS = {
    "mg": (1, 2, 2.5, 4, 5, 7.5, 10, 15, 20, 25, 30, 40, 50, 75, 80, 100, 125, 150, 200, 250,
           300, 400, 500, 650, 750, 850, 1000, 1500, 2000),
    "mcg": (12.5, 25, 50, 75, 100, 125, 150, 200, 250, 400, 500, 800),
    "g": (0.25, 0.5, 1, 1.5, 2, 3, 4, 4.5),
    "units": (2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 24, 30, 36, 40, 50),
    "ml": (2.5, 5, 10, 15, 20, 30, 50, 100, 250, 500, 1000),
    "mmol": (5, 10, 20, 30, 40, 50, 80),
    "puffs": (1, 2, 3, 4, 6, 8, 10),
    "tablets": (1, 2, 3, 4, 5, 6),
}

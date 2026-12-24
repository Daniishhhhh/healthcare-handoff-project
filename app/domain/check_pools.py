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
    "Aspirin", "Codeine", "Trimethoprim", "Erythromycin", "Clarithromycin", "Naproxen",
)

NON_DRUG_ALLERGENS = (
    "Latex", "Peanuts", "Shellfish", "Eggs", "Bee stings", "Adhesive tape", "Iodine contrast",
    "Soya", "Tree nuts", "Chlorhexidine", "Nuts", "Egg", "Peanut", "Strawberries", "Kiwi",
    "Sesame", "Gluten", "Cow's milk", "Fish", "Pollen", "House dust mite", "Wasp stings",
    "Nickel", "Contrast dye", "Elastoplast", "Gelatin",
)

# every allergy question draws from this, so a food or a drug is never the odd one out
ALLERGENS = NON_DRUG_ALLERGENS + (
    "Penicillin", "Amoxicillin", "Codeine", "Morphine", "Ibuprofen", "Aspirin", "Naproxen",
    "Trimethoprim", "Erythromycin", "Clarithromycin", "Vancomycin", "Gentamicin",
    "Doxycycline", "Metronidazole", "Ceftriaxone", "Phenytoin", "Allopurinol", "Ramipril",
    "Tramadol", "Nitrofurantoin", "Sulfa drugs",
)

REACTIONS = (
    "Rash", "Hives", "Anaphylaxis", "Angioedema", "Wheeze", "Nausea", "Vomiting",
    "Diarrhoea", "Itching", "Lip swelling", "Dizziness", "Headache", "Hypotension",
    "Stomach upset", "Flushing", "Shortness of breath", "Confusion", "Muscle pain",
    "Liver injury", "Kidney injury", "contact dermatitis", "skin blisters", "throat tightness",
    "facial redness", "fainting", "tongue swelling", "SJS", "AKI", "low platelets",
    "Throat closing", "Widespread redness", "Stomach cramps", "Sneezing attack",
)

CONDITIONS = (
    "temperature above 38.5 C", "systolic BP below 90", "oxygen saturation below 90 percent",
    "heart rate above 130", "new chest pain", "urine output below 30 ml per hour",
    "blood glucose below 4 mmol/L", "new confusion", "a seizure occurs",
    "potassium above 6.0", "respiratory rate above 28", "haemoglobin below 70",
    "black stools appear", "pain score above 7", "persistent vomiting",
    "new limb weakness", "the wound starts oozing", "a fall occurs",
    "calf swelling develops", "the drain output turns bloody",
    "GCS falls", "NEWS rises", "sats drop", "AF with RVR", "new AKI", "stridor",
    "chest pain returns", "fever comes back", "breathing worsens", "he pulls out the line",
    "she cannot swallow", "the dressing soaks through", "swelling gets bigger",
    "the patient becomes agitated", "observations deteriorate overnight",
    "INR > target", "Na+ < 125", "weight up 2 kg", "nil urine by morning", "ketones present",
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
    "cultures + abx, inform reg", "bladder scan, then catheter", "ECG + trop, call reg",
    "stop fluids, give diuretic", "fluid bolus, recheck BP", "CXR + ABG, d/w outreach",
    "d/w ITU", "senior r/v", "2222", "hold anticoagulant, G&S", "check BM, give dextrose",
    "Sit them up and give oxygen", "Ring the on-call consultant", "Stop the infusion and reassess",
    "Contact the family and the day team", "Repeat the observations in one hour",
    "Order an urgent scan and discuss with radiology",
)

TESTS = (
    "Full blood count", "Serum potassium", "Serum sodium", "Renal function panel",
    "Liver function tests", "C-reactive protein", "Blood cultures", "Urine culture",
    "Chest X-ray", "CT head", "12-lead ECG", "Troponin level", "Arterial blood gas",
    "Coagulation screen", "INR check", "HbA1c", "Thyroid function", "Lactate level",
    "D-dimer", "Magnesium level", "Vancomycin trough level", "Echocardiogram",
    "Abdominal ultrasound", "Sputum culture", "Group and save",
    "Repeat sodium", "Repeat magnesium", "Repeat glucose", "Repeat blood gas", "Repeat ECG",
    "Amylase result", "Stool sample result", "Ferritin level", "Phosphate recheck",
    "Procalcitonin", "BNP", "CK", "VBG", "PT/APTT", "rpt CRP", "rpt Mg", "bone profile",
    "Morning cortisol", "Gentamicin level at 18:00", "Ketones at four hours",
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
    ("angioedema", "lip swelling", "swollen lips", "anaphylaxis"),
    ("vomiting", "nausea", "stomach upset", "n&v"),
    ("itch", "itching", "pruritus", "rash"),
    ("diarrhoea", "diarrhea"),
    ("penicillins", "amoxicillin", "penicillin"),
    ("nsaids", "ibuprofen", "naproxen", "aspirin"),
    ("cephalosporins", "ceftriaxone"),
    ("opioids", "opiates", "morphine", "codeine", "tramadol", "oxycodone"),
    ("apixaban", "eliquis"),
    ("seizure", "seizures", "fit", "fits"),
    ("melaena", "melena", "black stools"),
    ("systolic", "sbp", "bp"),
    ("temperature", "temp"),
    ("heart rate", "hr"),
    ("respiratory rate", "rr"),
    ("haemoglobin", "hb"),
    ("potassium", "k", "k+", "u&es", "serum sodium"),
    ("urine culture", "msu", "csu"),
    ("ct head", "ct brain"),
    ("troponin", "trop"),
    ("echocardiogram", "echo"),
    ("soya", "soy"),
    ("arterial blood gas", "abg", "blood gas"),
    ("confusion", "delirium"),
)

STOPWORDS = frozenset(
    "a an and the of to in on at is are be if then or for with per new call give take "
    "above below review check level test tests serum blood patient occurs".split())

# wrong-only values used to make a fourth illness severity
EXTRA_SEVERITIES = ("Critical", "Guarded", "Improving")

DOSE_LADDERS = {
    "mg": (0.5, 1, 1.25, 2, 2.5, 3, 4, 5, 6, 7.5, 8, 10, 12.5, 15, 16, 20, 25, 30, 40, 50, 60,
           75, 80, 100, 120, 125, 150, 200, 250, 300, 400, 500, 600, 625, 650, 750, 850, 1000,
           1200, 1500, 2000),
    "mcg": (12.5, 25, 50, 62.5, 75, 100, 125, 150, 187.5, 200, 250, 400, 500, 800),
    "g": (0.25, 0.5, 1, 1.2, 1.5, 2, 2.5, 3, 4, 4.5),
    "units": (2, 4, 6, 8, 10, 12, 14, 16, 18, 20, 24, 30, 36, 40, 50),
    "ml": (2.5, 5, 10, 15, 20, 30, 50, 100, 250, 500, 1000),
    "mmol": (5, 10, 20, 30, 40, 50, 80),
    "puffs": (1, 2, 3, 4, 6, 8, 10),
    "tablets": (1, 2, 3, 4, 5, 6),
}

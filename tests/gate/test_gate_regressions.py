"""Regression tests for the findings of the attack on app/domain/gate.py. Synthetic data."""

from dataclasses import replace

import pytest

from app.domain.gate import evaluate

from tests.gate.test_gate import CLEAN, NOW, allergy, codes, med, plan, task, with_allergy, with_facts


# 1. wording that means "no allergy"
NO_ALLERGY = [
    "No known drug allergy", "No known allergy", "No allergies", "Nil known",
    "Nil known drug allergies", "N.K.D.A.", "NKFA", "No known allergies (NKDA)",
    "Nil allergies", "No drug allergies", "No known food or drug allergies",
]


@pytest.mark.parametrize("entry", NO_ALLERGY)
def test_no_allergy_wording_is_not_an_allergen(entry):
    assert "ALLERGY_CONTRADICTION" not in codes(with_facts(med(), allergy(entry)))
    listed = with_facts(med(), allergy(entry), allergy_status="HAS_ALLERGIES")
    assert "ALLERGY_NOT_LISTED" in codes(listed)


@pytest.mark.parametrize("entry", [
    "No known allergies except penicillin", "drug allergy", "penicillin, no other allergies",
])
def test_an_entry_naming_something_is_still_an_allergy(entry):
    assert "ALLERGY_CONTRADICTION" in codes(with_facts(med(), allergy(entry)))


# 2. a tolerated drug inside an allergy entry
@pytest.mark.parametrize("entry,drug", [
    ("Penicillin (tolerates amoxicillin)", "amoxicillin"),
    ("Penicillin - tolerates cefalexin", "cefalexin"),
    ("NSAIDs (tolerates aspirin)", "aspirin"),
    ("NSAIDs but aspirin OK", "aspirin"),
    ("Ibuprofen (can take paracetamol)", "paracetamol"),
])
def test_tolerated_drug_is_not_the_allergen(entry, drug):
    assert "DRUG_ALLERGY" not in codes(with_allergy(entry, drug=drug))


@pytest.mark.parametrize("entry,drug", [
    ("Penicillin (tolerates amoxicillin)", "flucloxacillin"),
    ("NSAIDs (tolerates aspirin)", "ibuprofen"),
    ("Penicillin (does not tolerate amoxicillin)", "amoxicillin"),
    ("Penicillin (doesn't tolerate amoxicillin)", "amoxicillin"),
    ("Penicillin, cannot take amoxicillin", "amoxicillin"),
    ("Penicillin - amoxicillin not tolerated", "amoxicillin"),
    ("NSAIDs but aspirin not OK", "aspirin"),
    ("Amoxicillin - poorly tolerated", "amoxicillin"),
    ("Penicillin (amoxicillin ok?)", "amoxicillin"),
    ("Tolerated penicillin before, then anaphylaxis", "penicillin"),
])
def test_tolerance_wording_does_not_hide_a_real_allergy(entry, drug):
    assert "DRUG_ALLERGY" in codes(with_allergy(entry, drug=drug))


def test_tolerance_in_one_entry_does_not_cancel_another():
    view = with_facts(
        med(drug="amoxicillin"), allergy("Penicillin (tolerates amoxicillin)"),
        allergy("amoxicillin", id="a2"), allergy_status="HAS_ALLERGIES")
    assert "DRUG_ALLERGY" in codes(view)


# 3. placeholders
@pytest.mark.parametrize("value", ["none", "n/a", "TBC", "unknown"])
def test_placeholders_do_not_fill_required_text(value):
    assert "DOSE_MISSING" in codes(with_facts(med(dose=value)))
    assert "MEDICATION_INCOMPLETE" in codes(with_facts(med(drug=value)))
    assert "EMPTY_SUMMARY" in codes(replace(CLEAN, summary=value))
    assert "MEDICATION_NO_REASON" in codes(with_facts(med(reason=value)))
    watcher = replace(CLEAN, illness_severity="WATCHER", facts=(plan(value, value),))
    assert "NO_CONTINGENCY" in codes(watcher)


# 4. PRN
@pytest.mark.parametrize("frequency", [
    "PRN", "as-needed", "if needed", "when needed", "as necessary", "if required",
    "PRN twice daily", "PRN thrice daily", "PRN every six hours",
    "PRN up to four times a day", "PRN as directed", "PRN as prescribed", "PRN tablets",
    "PRN sublingual", "PRN max 8 puffs/24h", "PRN, see chart",
])
@pytest.mark.parametrize("reason", ["", "new"])
def test_prn_without_indication(frequency, reason):
    view = with_facts(med(drug="morphine", frequency=frequency, reason=reason))
    assert "PRN_NO_INDICATION" in codes(view)


@pytest.mark.parametrize("drug", ["morphine PRN", "PRN morphine"])
def test_prn_in_the_drug_name(drug):
    assert "PRN_NO_INDICATION" in codes(with_facts(med(drug=drug, reason="new")))
    assert "PRN_NO_INDICATION" not in codes(with_facts(med(drug=drug, reason="pain")))
    assert "DRUG_ALLERGY" in codes(with_allergy("morphine", drug=drug))


# 5. the same drug written two ways
@pytest.mark.parametrize("stopped,started", [
    ("morphine", "morphine sulfate"), ("metoprolol", "Metoprolol tartrate"),
    ("frusemide", "furosemide"), ("co-amoxiclav", "Augmentin"),
    ("diclofenac sodium", "diclofenac"),
])
def test_start_and_stop_of_one_drug_written_two_ways(stopped, started):
    view = with_facts(med(drug=stopped, action="STOP"), med("m2", drug=started))
    assert "START_AND_STOP" in codes(view)


@pytest.mark.parametrize("stopped,started", [
    ("potassium chloride", "potassium citrate"), ("magnesium sulfate", "magnesium citrate"),
    ("sodium chloride", "sodium citrate"), ("ferrous sulfate", "ferrous fumarate"),
    ("insulin", "insulin glargine"),
])
def test_different_drugs_are_not_start_and_stop(stopped, started):
    view = with_facts(med(drug=stopped, action="STOP"), med("m2", drug=started))
    assert "START_AND_STOP" not in codes(view)


# 7 and 12. padded reasons
@pytest.mark.parametrize("reason", [
    "chest pain, pain worse on exertion", "High K, K 6.2", "eGFR low, low urine output",
    "DVT and PE, PE confirmed", "sepsis: sepsis screen positive",
])
def test_a_repeat_across_punctuation_is_not_padding(reason):
    assert "MEDICATION_PADDED_REASON" not in codes(with_facts(med(reason=reason)))


@pytest.mark.parametrize("reason", [
    "for AKI and for AKI", "because of AKI because of AKI", "AKI, AKI", "dose reduction",
])
def test_repeated_or_empty_reasons(reason):
    assert "MEDICATION_PADDED_REASON" in codes(with_facts(med(reason=reason)))


# 8. notes that agree with the entries, or say nothing
def test_note(note, title):
    view = replace(CLEAN, tasks=(task(title=title),), pending_test_notes=note)
    assert "UNSTRUCTURED_TEST_NOTE" not in codes(view)


test_note = pytest.mark.parametrize("note,title", [
    ("Blood cultures pending", "Blood culture"), ("LFTs pending", "LFT"),
    ("LFT pending", "LFTs"), ("FBC due", "Full blood count"),
    ("Repeat labs at 6", "Repeat labs"), ("Repeat potassium level", "Repeat K level"),
    ("Trop at 14:00", "Troponin"), ("U&Es at 18:00", "U&E"),
])(test_note)


@pytest.mark.parametrize("note", [
    "No new medications", "No changes to regular meds", "None at present", "Nil new",
    "Unchanged", "None outstanding", "Nothing outstanding",
])
def test_a_note_saying_nothing_is_there(note):
    view = replace(CLEAN, medication_notes=note, pending_test_notes=note)
    assert evaluate(view, NOW) == []


@pytest.mark.parametrize("note", ["No changes except warfarin stopped", "No new warfarin"])
def test_a_note_with_an_exception_still_warns(note):
    assert "UNSTRUCTURED_MEDICATION_NOTE" in codes(replace(CLEAN, medication_notes=note))


@pytest.mark.parametrize("note,drug", [
    ("Augmentin started", "co-amoxiclav"), ("Tazocin started", "piperacillin-tazobactam"),
    ("pip-taz started", "piperacillin-tazobactam"), ("KCl started", "potassium chloride"),
    ("Vit D started", "vitamin D"), ("insulin started", "insulin glargine"),
])
def test_note_may_use_another_name_for_a_listed_drug(note, drug):
    view = replace(with_facts(med(drug=drug)), medication_notes=note)
    assert "UNSTRUCTURED_MEDICATION_NOTE" not in codes(view)


# 9. one trivial shared word or number
@pytest.mark.parametrize("note,title", [
    ("MRI head at 2 pending", "Troponin 2"), ("Echo booked for 3 May", "CT day 3"),
    ("E coli sensitivities awaited", "U&E"), ("CT C spine awaited", "Hep C"),
    ("CT chest pending", "CT head"), ("Chest X-ray pending", "Chest CT"),
])
def test_a_trivial_shared_word_does_not_cover_a_test_note(note, title):
    view = replace(CLEAN, tasks=(task(title=title),), pending_test_notes=note)
    assert "UNSTRUCTURED_TEST_NOTE" in codes(view)


@pytest.mark.parametrize("note,drug", [
    ("Stopped insulin glargine", "insulin aspart"),
    ("Stopped apixaban, started D", "vitamin D"),
])
def test_a_trivial_shared_word_does_not_cover_a_medication_note(note, drug):
    view = replace(with_facts(med(drug=drug)), medication_notes=note)
    assert "UNSTRUCTURED_MEDICATION_NOTE" in codes(view)


# 10. phrases inside specific instructions
@pytest.mark.parametrize("text", [
    "Keep an eye patch on the left eye overnight", "Switch to PO when able to swallow safely",
    "Mobilise when able to weight bear", "Physio review soon after 14:00",
])
def test_specific_instructions_are_not_vague(text):
    assert "VAGUE_WORDING" not in codes(replace(CLEAN, summary=text))


# 11. abbreviations, spellings and brand names
@pytest.mark.parametrize("substance,drug", [
    ("penicillin", "Pip/Taz"), ("penicillin", "pip-taz"), ("penicillin", "amoxycillin"),
    ("PCN", "amoxicillin"), ("sulfa", "Bactrim"), ("sulfa", "Septrin"), ("sulfa", "TMP-SMX"),
    ("Bactrim", "co-trimoxazole"), ("co-trimoxazole", "trimethoprim"),
    ("aspirin", "acetylsalicylic acid"), ("morphine", "Oramorph"), ("Codeine", "co-codamol"),
])
def test_other_names_match_the_allergy(substance, drug):
    assert "DRUG_ALLERGY" in codes(with_allergy(substance, drug=drug))


def test_sulfa_allergy_does_not_cover_plain_trimethoprim():
    assert "DRUG_ALLERGY" not in codes(with_allergy("sulfa", drug="trimethoprim"))


@pytest.mark.parametrize("entry", ["not known", "unknown", "to be confirmed"])
def test_an_uncertain_entry_does_not_mean_no_allergy(entry):
    assert "ALLERGY_CONTRADICTION" in codes(with_facts(med(), allergy(entry)))


@pytest.mark.parametrize("note,title", [("bloods pending", "Morning bloods"),
                                        ("labs due", "Repeat labs")])
def test_a_general_bloods_note_is_covered_by_a_bloods_task(note, title):
    view = replace(CLEAN, tasks=(task(title=title),), pending_test_notes=note)
    assert "UNSTRUCTURED_TEST_NOTE" not in codes(view)


def test_nothing_new_followed_by_something_pending_still_warns():
    view = replace(CLEAN, tasks=(), pending_test_notes="No change. Test pending")
    assert "UNSTRUCTURED_TEST_NOTE" in codes(view)


@pytest.mark.parametrize("note", ["TBC", "tbd", "unknown", "Not known", "to be confirmed"])
def test_an_uncertain_note_still_warns(note):
    view = replace(CLEAN, medication_notes=note, pending_test_notes=note)
    assert {"UNSTRUCTURED_MEDICATION_NOTE", "UNSTRUCTURED_TEST_NOTE"} <= codes(view)


@pytest.mark.parametrize("value", ["\u2193Na", "\u2191 Na", "Na+", "Na \u2193"])
def test_sodium_shorthand_is_not_a_placeholder(value):
    assert "MEDICATION_NO_REASON" not in codes(with_facts(med(reason=value)))
    watcher = replace(CLEAN, illness_severity="WATCHER", facts=(plan(condition=value),))
    assert "NO_CONTINGENCY" not in codes(watcher)


@pytest.mark.parametrize("value", ["NA", "N/A", "n/a."])
def test_not_applicable_is_still_a_placeholder(value):
    assert "MEDICATION_NO_REASON" in codes(with_facts(med(reason=value)))


@pytest.mark.parametrize("note,title", [
    ("Ultrasound abdomen pending", "USS abdomen"), ("USS abdominal awaited", "USS abdomen"),
    ("MRI brain pending", "MRI head"),
])
def test_imaging_synonyms_agree(note, title):
    view = replace(CLEAN, tasks=(task(title=title),), pending_test_notes=note)
    assert "UNSTRUCTURED_TEST_NOTE" not in codes(view)


@pytest.mark.parametrize("entry", [
    "No known drug allergies, food allergy", "Nil drug allergies; food allergies",
])
def test_an_unnamed_allergy_after_a_negation_is_kept(entry):
    assert "ALLERGY_CONTRADICTION" in codes(with_facts(med(), allergy(entry)))


@pytest.mark.parametrize("entry", ["NKDA, NKFA", "No drug allergies, no food allergies", "N. K. D. A."])
def test_several_negative_clauses_list_no_allergen(entry):
    assert "ALLERGY_CONTRADICTION" not in codes(with_facts(med(), allergy(entry)))


# last repair before the freeze
@pytest.mark.parametrize("entry", [
    "No known medication allergies", "No known medicine allergies", "No allergies reported",
    "None reported", "Denies any drug allergies", "No known drug allergies or intolerances",
    "No known adverse drug reactions", "NKDA - confirmed with patient", "NKDA (confirmed)",
    "NKDA, confirmed with family", "Drug allergies - none", "No known allergies to any medication",
])
def test_recording_words_do_not_make_an_allergen(entry):
    assert "ALLERGY_CONTRADICTION" not in codes(with_facts(med(), allergy(entry)))


@pytest.mark.parametrize("entry", [
    "NKDA except penicillin", "NKDA, food allergy", "NKDA not confirmed",
    "Penicillin - confirmed with patient", "Adverse reaction reported",
])
def test_an_entry_with_more_than_that_is_still_an_allergy(entry):
    assert "ALLERGY_CONTRADICTION" in codes(with_facts(med(), allergy(entry)))


@pytest.mark.parametrize("entry", [
    "Penicillin tolerates amoxicillin", "Penicillin (has tolerated amoxicillin)",
    "Penicillin (previously tolerated amoxicillin)",
    "Penicillin (not severe; tolerates amoxicillin)",
    "Penicillin (tolerates amoxicillin, cefalexin)",
])
def test_more_tolerance_phrasings(entry):
    assert "DRUG_ALLERGY" not in codes(with_allergy(entry, drug="amoxicillin"))
    assert "DRUG_ALLERGY" in codes(with_allergy(entry, drug="flucloxacillin"))


@pytest.mark.parametrize("entry", [
    "Penicillin never tolerated amoxicillin", "Penicillin has not tolerated amoxicillin",
    "Penicillin unclear if tolerates amoxicillin", "Penicillin doesnt tolerate amoxicillin",
    "Penicillin (tolerates amoxicillin with rash)",
    "Penicillin (tolerates cefalexin), amoxicillin",
])
def test_doubtful_tolerance_still_blocks(entry):
    assert "DRUG_ALLERGY" in codes(with_allergy(entry, drug="amoxicillin"))


def both(stopped, started):
    return codes(with_facts(med(drug=stopped, action="STOP"), med("m2", drug=started)))


@pytest.mark.parametrize("stopped,started", [
    ("digoxin 125 micrograms", "digoxin"), ("digoxin 125 \u00b5g", "digoxin"),
    ("amlodipine besilate", "amlodipine"), ("salbutamol inhaler", "salbutamol"),
    ("fentanyl", "fentanyl patch"), ("salbutamol nebs", "salbutamol nebules"),
])
def test_start_and_stop_with_a_unit_salt_or_form_on_one_side(stopped, started):
    assert "START_AND_STOP" in both(stopped, started)


@pytest.mark.parametrize("stopped,started", [
    ("salbutamol inhaler", "salbutamol nebules"), ("morphine MR", "morphine"),
    ("isosorbide mononitrate", "isosorbide dinitrate"),
])
def test_different_forms_or_drugs_are_not_start_and_stop(stopped, started):
    assert "START_AND_STOP" not in both(stopped, started)


@pytest.mark.parametrize("frequency", [
    "PRN p.o.", "PRN b.d.", "PRN q.d.s.", "PRN i.v.", "PRN before bed", "PRN overnight",
    "PRN orally", "PRN inhaler", "PRN nebs", "PRN liquid",
])
def test_dosing_and_form_words_are_no_indication(frequency):
    found = codes(with_facts(med(drug="morphine", reason="", frequency=frequency)))
    assert "PRN_NO_INDICATION" in found


@pytest.mark.parametrize("text", ["as charted", "As per drug chart", "see chart", "as prescribed"])
def test_a_pointer_does_not_fill_a_required_text(text):
    assert "DOSE_MISSING" in codes(with_facts(med(dose=text)))
    assert "MEDICATION_INCOMPLETE" in codes(with_facts(med(drug=text)))
    assert "EMPTY_SUMMARY" in codes(replace(CLEAN, summary=text))
    assert "NO_CONTINGENCY" in codes(replace(
        CLEAN, facts=(plan("BP falls", text),), illness_severity="WATCHER"))


def test_a_pointer_with_content_still_counts():
    assert "DOSE_MISSING" not in codes(with_facts(med(dose="5 mg as charted")))
    assert "EMPTY_SUMMARY" not in codes(replace(CLEAN, summary="Sepsis, treated as per protocol"))

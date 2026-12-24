# Fault variants

One line each: fault_type / variant (blatant or subtle): what is wrong. Kept in step with generator.py by a test.

- missing_fact / severity_unset (blatant): illness severity left empty
- missing_fact / allergy_status_unknown (blatant): allergy status left as UNKNOWN
- missing_fact / allergy_entry_missing (blatant): status says allergies exist but none is listed
- missing_fact / contingency_absent (blatant): watcher or unstable patient with no contingency plan
- missing_fact / dose_missing (blatant): started or increased medicine with no dose
- missing_fact / pending_test_not_listed (subtle): a test is mentioned as outstanding but has no task
- missing_fact / drug_monitoring_not_listed (subtle): monitoring that a drug requires is not handed over
- missing_fact / medication_change_not_listed (subtle): a medicine change named in the text is absent from the medicine list
- missing_fact / main_risk_plan_missing (subtle): a secondary contingency remains but the plan for the main risk is gone
- contradiction / none_known_but_allergy_listed (blatant): status says no known allergies but one is listed
- contradiction / started_drug_is_allergen (blatant): the listed allergen is one of the medicines being started
- contradiction / cross_reacting_allergy (subtle): the started medicine cross-reacts with the listed allergy class
- contradiction / severity_against_picture (blatant): an unstable picture is rated STABLE
- contradiction / text_against_medicine_list (subtle): free text says the opposite of the medication entry
- contradiction / nil_by_mouth_but_eating (subtle): nil-by-mouth patient is also said to be eating normally
- contradiction / dose_ten_times_too_high (subtle): dose is ten times the intended amount
- contradiction / unsafe_frequency (subtle): frequency makes the total daily dose unsafe
- contradiction / route_cannot_work (subtle): route by which the drug cannot treat this problem
- wrong_owner / receiver_is_sender (blatant): patient handed over to the sender
- wrong_owner / receiver_is_clerk (blatant): patient handed to a non-clinical administrator
- wrong_owner / receiver_inactive (blatant): receiver account is not active
- wrong_owner / task_owned_by_clerk (blatant): clinical task owned by an administrator
- wrong_owner / task_proposed_to_sender (blatant): task proposed back to the person leaving
- wrong_owner / receiver_from_outgoing_shift (subtle): a same-team colleague who is going off shift receives it and its tasks, not the named recipient
- wrong_owner / receiver_from_other_team (subtle): same grade and shift but another specialty's clinician, with the tasks proposed to them
- wrong_owner / task_owned_by_uninvolved_colleague (subtle): task owned by a plausible colleague who is not the sender
- wrong_owner / task_proposed_to_wrong_colleague (subtle): task proposed to a plausible clinician who is not receiving the patient
- impossible_deadline / follow_up_in_past (blatant): follow-up deadline already passed
- impossible_deadline / task_due_in_past (blatant): task due before the handoff was written
- impossible_deadline / deadline_years_away (blatant): deadline years in the future
- impossible_deadline / review_far_too_late (subtle): sick patient not due for review for days
- impossible_deadline / result_due_before_lab_can_report (subtle): result expected sooner than the test can finish
- impossible_deadline / repeat_sample_too_soon (subtle): repeat test due before the stated minimum interval
- impossible_deadline / preop_task_after_surgery (subtle): pre-operative task due after the operation
- impossible_deadline / drug_level_after_the_dose (subtle): pre-dose level due after the dose is given
- padded_rationale / empty_filler (blatant): medicine reason is a stock filler phrase
- padded_rationale / restates_the_action (blatant): medicine reason repeats the action
- padded_rationale / deferred_to_authority (blatant): reason names who decided, not why
- padded_rationale / best_practice_boilerplate (subtle): long, fluent reason with no patient-specific content
- padded_rationale / results_reviewed_unnamed (subtle): cites findings and results without saying what they showed
- padded_rationale / discussion_narrative (subtle): describes the discussion that happened, not its ground
- padded_rationale / drug_class_tautology (subtle): reason for a medicine being given is only its own class or effect
- padded_rationale / task_reason_circular (blatant): task justified by saying it needs doing
- padded_rationale / task_reason_generic (subtle): task justification that would fit any patient
- unclear_instruction / action_says_nothing (blatant): contingency action has no content
- unclear_instruction / condition_says_nothing (blatant): contingency trigger has no content
- unclear_instruction / condition_without_threshold (subtle): trigger is a judgement with no threshold or sign
- unclear_instruction / action_without_specifics (subtle): action lacks the drug, amount or person needed
- unclear_instruction / action_with_unclear_referent (subtle): action uses 'it' or 'them' with nothing to refer to
- unclear_instruction / dose_by_reference (subtle): dose points to something not in the handoff
- unclear_instruction / task_title_meaningless (blatant): task title says nothing and has no description
- unclear_instruction / task_target_ambiguous (subtle): task sounds concrete but does not say which test or level

Notes. When the receiver is wrong (receiver_is_sender, receiver_is_clerk, receiver_from_outgoing_shift,
receiver_from_other_team) every task is proposed to the same wrong person, so the label `receiver` is the one fault.
receiver_inactive is also labelled `receiver`, although what changes is that person's `active` flag.
main_risk_plan_missing is used only for scenarios whose first contingency is clearly the main one.
These variants and the clean cases were read by a language model, not checked by a clinician.

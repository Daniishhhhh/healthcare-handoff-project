# Prior-art and evidence review

Searches ran up to 24 December 2026. This is not a patent freedom-to-operate opinion. "We found no" means our searches did not find it. It does not mean it does not exist.

Terms used below:

- **Idea A.** A receiving clinician answers questions with the handoff hidden. Fixed rules build the questions and answer keys from structured fields. The number of questions rises with risk. A wrong answer shows the source line, then asks a different question on the same fact. The receiver cannot accept in the normal way until the check is passed (one wrong first answer is allowed when four facts are asked). An audited emergency override and a reassignment by an admin move responsibility without it. Senders see how often each kind of fact was missed across their handoffs.
- **Idea B.** Each open task is accepted, declined or queried. No open task is left without an accountable owner.
- **Idea C.** A public fault-injection benchmark for handoff readiness gates.

## 1. Short answer

**Question 1: is there a check of the receiver that gates the transfer (idea A)?**

- We found no prior system that combines all of idea A.
- We found many of its parts, some already joined together.
- The nearest items are [shift-handoff-kit](https://github.com/moataz-eldekin/shift-handoff-kit), a [sealed-plan publication](https://github.com/unpatentable/innovation-sealed-plan-handoff-fit-test-with-receptor-model-inversion-of-receiver-understan), [Handoff Quiz](https://github.com/warmarkn/handoff-quiz), the [PKAT study](https://pubmed.ncbi.nlm.nih.gov/24482325/) and an [open research proposal](https://github.com/Unjuno/agent-interface/issues/6112).
- shift-handoff-kit already blocks a clinical acceptance until a read-back passes a plain-code check. The handoff stays visible, and a tick clears a missed point.
- Three sceptics each rated idea A an "obvious combination".

**Question 2: is per-task ownership new (idea B)?**

- We found no prior system that has per-task accept, decline and query together with a checked rule that every open task has an accountable owner, in clinical handoff.
- The parts are well established. Treat idea B as an application of known patterns.
- We did not read the full text of the 2011 Grando paper. It may state more than its abstract.

**Question 3: how are handoff tools evaluated, and is there a benchmark (idea C)?**

- Most reviewed evaluations were observational, quasi-experimental or pilots.
- We found no public fault-injection benchmark aimed at handoff readiness gates that works across systems.
- Injecting faults to test clinical software is not new.
- The search on idea C was thin.

**Question 4: what is known about hard stops, overrides and time cost?**

- There is evidence on medication alerts, other hard stops and structured handoffs.
- We found no study that measures the added time or override rate of a receiver comprehension gate.

## 2. Prior art

"Selected passages" means only parts of the document were read. Patents have no DOI here. Patent years are publication or grant years.

### 2.1 Receiver checks, gates and quizzes

| Source (title, authors, year, link) | What it does | Closest overlap with us | What is left for us | Read |
|---|---|---|---|---|
| [shift-handoff-kit (open-source I-PASS shift handoff app)](https://github.com/moataz-eldekin/shift-handoff-kit), moataz-eldekin, 2026 | Clinical handoff app. The receiver types a read-back. Plain code checks key points. The server refuses acceptance until each is said or ticked. An LLM writes the summary. | Hard block on a clinician acceptance. Misses are logged and shown to the outgoing clinician. Its tests include faulty drafts and wrong read-backs. | Open-book. A tick clears a miss. No closed questions, second question or risk-based count seen. Its authors call the evaluation "a smoke test, not validation". | README and selected source code. Not run. |
| [Sealed-Plan Handoff Fit Test with Receptor-Model Inversion of Receiver Understanding](https://github.com/unpatentable/innovation-sealed-plan-handoff-fit-test-with-receptor-model-inversion-of-receiver-understan), Unpatentable.org, 2026 (defensive publication) | Hides some plan items. The receiver speaks a plan. Software matches it and shows gaps to both clinicians. No evaluation. | Hidden content, criticality weighting, logged emergency bypass. An unresolved top-criticality item keeps the patient "open". | It fails open on a tap, the word "show" or after 90 seconds. It uses LLM methods. No second question on a miss. Scores are not tied to individuals. | README, with keyword passages of the reports |
| [\[Research\] Critical-field receiver synthesis before human takeover activation (issue 6112)](https://github.com/Unjuno/agent-interface/issues/6112), Unjuno, 2026 | Proposal for AI-to-human takeover. The receiver restates critical fields. Mismatches are resolved before responsibility starts. | Gate on responsibility, deterministic checks, a new scenario question, emergency release. | Not clinical and no participants. It warns a checker "cannot prove a human understood the packet". | Full text |
| [Handoff Quiz](https://github.com/warmarkn/handoff-quiz), warmarkn, 2026 | Phone app. Fixed rules turn a clinical sign-out into multiple-choice questions and answer keys. | Rule-built questions asked without showing the sign-out. It can quote the source line. | A study aid. No transfer of responsibility, sender view or risk scaling. A miss re-queues the same question. It parses free text. | README and selected code |
| [A tool to measure shared clinical understanding following handoffs to help evaluate handoff quality (PKAT)](https://pubmed.ncbi.nlm.nih.gov/24482325/), Bates et al., 2014, doi 10.1002/jhm.2147 | Short patient-specific questionnaire completed by senders and receivers around 90 real ICU handoffs. | Its authors suggest using it "as a final handoff safety check to confirm consensus before transfer of responsibility". | Suggested, not built. Paper forms. It scores agreement, not a record-based key. | Selected passages of full text |
| [Understanding-First AI Engineering: Purposes, Reference Architecture, and Architectural Patterns for Human Understanding](https://arxiv.org/abs/2611.13022), Zhu, Lu, Ding, 2026 | General pattern: test the receiving group at handover, record gaps and follow up. | Tested handover with recorded gaps. | Not clinical and no concrete mechanism. It says checking "supports, but does not authorise, transfer of responsibility". | Selected passages |
| [PaniniQA: Enhancing Patient Education Through Interactive Question Answering](https://arxiv.org/abs/2308.03253), Cai, Yao, Liu, Wang, Reilly, Zhou, Li, Cao, Kapoor, Bajracharya, Berlowitz, Yu, 2023, doi 10.1162/tacl_a_00616 | Asks patients questions about discharge instructions. LLMs check answers and correct them. | An automated question, check and remediate loop on clinical text. | Users are patients. LLM-based. Gates nothing. A keyword search found no different question on the same fact. | Selected passages of full text |
| [Methods for establishing certifiable informed consent for a medical procedure (US5799282A)](https://patents.google.com/patent/US5799282A/en), Rakshit, Judd, 1998 | Consent software that teaches, tests and certifies mastery. | After a wrong answer: a new explanation and "an alternative form of the question". | Patient consent. It does not quote the source line. | Patent text (passages) |
| [Methods and systems for assuring compliance (US8606595B2)](https://patents.google.com/patent/US8606595B2/en), Udani, 2013 | Its description includes e-consent questions. | Re-displays and can highlight the section holding the answer. | It asks the same question again. Not handoff. | Patent text (passages) |
| [Methods and apparatus for authenticating informed consent (US6171112B1)](https://patents.google.com/patent/US6171112B1/en), Clark, Morgan, 2001 | Consent presentation with scored summary questions. | Claim 7 lists repeating material or giving an additional question below a threshold. | Patient consent. No hidden-source condition or sender feedback seen. | Patent text (passages) |
| [Systems and methods for automated informed consent (US20120310670A1)](https://patents.google.com/patent/US20120310670A1/en), Pruitt, 2012 | Consent with quizzes. | A set number of correct answers is needed before consent. Description only. | Not handoff. | Patent text (passages) |
| [Handover assistant for machine to driver transitions (US12325453B2)](https://patents.google.com/patent/US12325453B2/en), Alvarez et al., 2025 | Grants or denies vehicle control based on whether the person seems confused. | The description discloses a multiple-choice question where a wrong answer can block handover. The claims cover the confusion gate, not the question. | Vehicle domain. No source line or second question. | Patent text (passages) |
| [An Evaluation of Inclusive Dialogue-Based Interfaces for the Takeover of Control in Autonomous Cars](https://doi.org/10.1145/3172944.3172990), Politis et al., 2018 | Simulator test of takeover concepts, including one that asks the driver questions. | Questions at the moment of takeover, tested with users. A countdown was preferred. | Not clinical. The abstract does not say a wrong answer blocked takeover. | Abstract |
| [Enabling secure handover of information between users (US11087240B2)](https://patents.google.com/patent/US11087240B2/en), Mason, Brosens-Kessels, Du, Kaufholz, 2021 | Detects which handover items were and were not said, and reports this. | Claimed check of clinical handover content, including what was missed. | No questions to the receiver and no block in the claims. | Patent text (passages) |
| [Testing information comprehension of contact center users (US20050014116A1)](https://patents.google.com/patent/US20050014116A1/en), Reid et al., 2005 | Quizzes staff on notices, stores results, sends corrections. | Poor results lead to review of the content. | No responsibility gate. No per-fact feedback to a sender. | Patent text (passages) |
| [Mobile patient alarm display (US10667764B2)](https://patents.google.com/patent/US10667764B2/en), Ahmed et al., 2020 | Claim 32 completes a two-clinician handoff after review confirmations. | Software-gated clinical handoff completion. | A confirmation, not a test. | Patent text (passages) |
| [Mobile patient alarm display (US11109818B2)](https://patents.google.com/patent/US11109818B2/en), Ahmed et al., 2021 | Its description includes a shift-change handoff with confirmations. | Records that review was confirmed. | A click. No questions. | Patent text (description passages) |
| [用于医护人员交接班系统 (Shift handover system for medical staff, CN106202885A)](https://patents.google.com/patent/CN106202885A/zh), 权超, 2016 | The receiver must verify identity and confirm. Description: within ten minutes, with a "doubtful" option. | Confirmation needed for a valid handover. | No content questions seen. | Patent text (passages) |
| [Method and system for steady switching of shift change in digital operation rule of nuclear power station (CN102543233A)](https://patents.google.com/patent/CN102543233A/en), Wen et al., 2012 | Checks takeover authority and moves active procedures to the new account. | Software gate at handover. | Gates on authority, not understanding. | Patent text (machine translation) |
| [Computerized rule based systems and methods for providing interactive handoff protocol user interfaces (US11348681)](https://patents.google.com/patent/US11348681) and [US12165765](https://patents.google.com/patent/US12165765), Morrow et al., 2022 and 2024 | Patient transport. The next step unlocks after ID verification. | Rule-based handoff with a software gate. | Checks identity, not understanding. | Patent text (passages) |
| [System and method for distributing notifications to a group of recipients (US8166126B2)](https://patents.google.com/patent/US8166126B2/en), Bristow, St. Clair, 2012 | Collects confirmation that a message was understood. May ask a further question. | Recorded understanding. | Self-declared. No gate. | Patent text (passages) |
| [quiz-gate (SKILL.md in nbbaier/agent-skills)](https://github.com/nbbaier/agent-skills/blob/main/skills/quiz-gate/SKILL.md), Nico Baier, 2026 | A coding agent quizzes the user before merging AI-written work. | Scaled question count, exact source lines after a miss, a follow-up question, override, recorded gaps. | Code, not patients. An LLM writes and grades. Enforced by instruction only. | Full text |
| [Commit Comprehension Gate](https://github.com/islandbytesio/commit_comprehension_gate), IslandBytes, 2026 | Required pull request check with three LLM-written questions. | An enforced quiz gate with a maintainer override. Marked "Patent Pending". | Not handoff. Fixed count. | README (selected lines) |
| [PR Quiz (GitHub Action)](https://github.com/dkamm/pr-quiz), dkamm, repository created 2025 | LLM quiz on a pull request, with time and attempt limits. | Quiz before proceeding. | Not clinical or rule-built. | README |
| [All About: Release Conditions (Brightspace help)](https://www.torontomu.ca/courses/instructors/tutorials/course-user-mgt/all-about--release-conditions/), Toronto Metropolitan University, undated | Course content unlocks after a quiz score. | Pass before the next step is routine. | Course knowledge, not patient state. | Product page |
| [The iPLEDGE REMS Guide to Isotretinoin for Patients Who Can Get Pregnant](https://mydoctor.kaiserpermanente.org/ncal/Images/iPLEDGE%20REMS%20Guide%20for%20Patients%20Who%20Can%20Get%20Pregnant%20%281%29_tcm75-2096922.pdf), 2021 | Drug access needs correct answers to comprehension questions. | National software comprehension gate on a clinical step. | Tests patients on general safety knowledge. | Keyword passages. Later 2026 changes not opened. |
| [Improving biobank consent comprehension: a national randomized survey to assess the effect of a simplified form and review/retest intervention](https://pmc.ncbi.nlm.nih.gov/articles/PMC5391302/), Beskow et al., 2017, doi 10.1038/gim.2016.157 | Randomised survey. A missed item shows the section, then an alternate item. Scores improved in every group. | Our remediation step, with fixed questions and no LLM. | Lay people, hypothetical biobank, no block. | Full text |
| [Repeated assessments of informed consent comprehension among HIV-infected participants of a three-year clinical trial in Botswana](https://pubmed.ncbi.nlm.nih.gov/22046230/), Chaisson et al., 2011, doi 10.1371/journal.pone.0022696 | Trial entry needed at least 16 of 20 correct. | Pass mark as a hard condition. | Research consent, not handoff. | Abstract |
| [ADM-140 Written Directive System](https://public.powerdms.com/NNPD1/documents/57), Newport News Police Department, 2025 | A directive may carry a test that must be passed to acknowledge it. | A test gate with retakes and supervisor escalation. | Policy documents, open book. | Testing section of full text |
| [To Trust or to Think: Cognitive Forcing Functions Can Reduce Overreliance on AI in AI-assisted Decision-making](https://arxiv.org/abs/2102.09692), Buçinca, Malaya, Gajos, 2021, doi 10.1145/3449287 | Experiment on making users think before acting on AI advice. | A reason to add a forcing step. Least liked designs cut overreliance most. | Not handoff. | Abstract |
| [A Review of Situation Awareness Assessment Approaches in Aviation Environments](https://arxiv.org/abs/1803.08067), Nguyen et al., 2019, doi 10.1109/JSYST.2019.2918283 | Describes freeze-probe methods: blank the displays, then ask. | Hide then ask is standard measurement. | Simulators. May measure memory, not awareness. | Freeze-probe section |

### 2.2 I-PASS, clinical handoff practice and receiver research

| Source (title, authors, year, link) | What it does | Closest overlap with us | What is left for us | Read |
|---|---|---|---|---|
| [I-PASS, a Mnemonic to Standardize Verbal Handoffs](https://news.ipassinstitute.com/hubfs/I-PASS-mnemonic.pdf), Starmer et al., 2012, doi 10.1542/peds.2011-2966 | Defines I-PASS, ending in "Synthesis by receiver". | A receiver check is a required element. | Verbal. No software check seen in the text. | Full text (figure with definitions not rendered) |
| [Implementation of the I-PASS handoff program in diverse clinical environments: A multicenter prospective effectiveness implementation study](https://pubmed.ncbi.nlm.nih.gov/36326255/), Starmer et al., 2023, doi 10.1002/jhm.12979 | 32 hospitals. Observers scored handoffs. | Synthesis is measured. | Human scoring, no gate in the abstract. | Abstract |
| [Changes in medical errors after implementation of a handoff program](https://pubmed.ncbi.nlm.nih.gov/25372088/), Starmer et al., 2014, doi 10.1056/NEJMsa1405556 | Nine-hospital study of the I-PASS bundle. | Main outcome evidence. | Does not isolate synthesis. The abstract does not mention it. | Abstract |
| [I-PASS For Patient Care Report/Handoffs (nursing education slides)](https://www.texaschildrens.org/sites/default/files/uploads/documents/TCH%20NPD%20I-PASS%20for%20Patient%20Care%20Report.Handoffs.pdf), Texas Children's Hospital, about 2019 | Both clinicians attest in a REDCap peer assessment that synthesis was done. | Synthesis recorded in software. | An attestation only. | Full text |
| [Using I-PASS to improve nursing handoffs across the continuum of care at a tertiary oncology hospital](https://pmc.ncbi.nlm.nih.gov/articles/PMC12458891/), Ait Aiss et al., 2025, doi 10.1136/bmjoq-2025-003443 | A record flowsheet notes that a handoff happened and between whom. | Receiver identity recorded. | Content not checked. Nothing forced. | Full text |
| [Improving Structured Handoff Documentation in a Pediatric Emergency Department](https://pmc.ncbi.nlm.nih.gov/articles/PMC12928866/), Hammett et al., 2026, doi 10.1097/pq9.0000000000000870 | Note template. Synthesis was left out because the receiver writes the note. It was encouraged verbally. | Receiver authorship is an alternative to a check. | No verification. | Full text |
| [I-PASS Institute, Our Solution page](https://www.ipassinstitute.com/solution), undated | Written handoff tool, training and observation tools. | Vendor measures adherence with observers. | The page describes no receiver gate. This does not show the product lacks one. | Product page |
| [Brief, Handoff, Backbrief, Forecast, Review: A Communication Cycle for Safer Trauma and Surgical Intensive Care Unit Transitions](https://pubmed.ncbi.nlm.nih.gov/43042189/), Stephens, Biswas, 2026, doi 10.36518/2689-0216.2623 | Proposes a cycle with a receiver backbrief. | Receiver synthesises high-risk items and ownership. | No software or gate in the abstract. | Abstract |
| [Clinical Handover as Craft, Not Checklist](https://pmc.ncbi.nlm.nih.gov/articles/PMC13051328/), Ambe, Brown, Bodnar, Grundgeiger, Rothwell, Matthews, 2026, doi 10.1111/1742-6723.70247 | Opinion piece against judging handover by checklist conformity. | It argues we should "assess quality in context rather than equating it with compliance". Its concern is compliance checking "if it is the sole metric of quality". | A challenge to fixed rules, not a rival system. | Full text (relevant passages) |
| [Technological Solutions to Improve Inpatient Handover in the Era of Artificial Intelligence: Scoping Review](https://pubmed.ncbi.nlm.nih.gov/40743446/), Agha-Mir-Salim et al., 2025, doi 10.2196/70358 | 53 technology studies. | Maps the tool landscape. | The abstract mentions no comprehension gate. | Abstract |
| [Identification of patient information corruption in the intensive care unit: using a scoring tool to direct quality improvements in handover](https://pubmed.ncbi.nlm.nih.gov/19770735/), Pickering, Hurley, Marsh, 2009, doi 10.1097/CCM.0b013e3181a96267 | Doctors' recall is scored against the medical record. | Receiver testing with a record-based key. | Measurement, not a gate. | Abstract |
| [Interns overestimate the effectiveness of their hand-off communication](https://pubmed.ncbi.nlm.nih.gov/20142285/), Chang et al., 2010, doi 10.1542/peds.2009-0351 | Compares what senders think was conveyed with what receivers report. | Shows missed key facts. | Not a hidden-recall test or gate. | Abstract |
| [Read-back improves information transfer in simulated clinical crises](https://pubmed.ncbi.nlm.nih.gov/25114268/), Boyd et al., 2014, doi 10.1136/bmjqs-2014-003096 | Links read-back to knowing the information. | A cheaper rival method. | Observational. Not shift handoff. | Abstract |
| [Implementing situation-background-assessment-recommendation in an anaesthetic clinic and subsequent information retention among receivers: A prospective interventional study of postoperative handovers](https://pubmed.ncbi.nlm.nih.gov/26760400/), Randmaa et al., 2016, doi 10.1097/EJA.0000000000000335 | Measures what receivers recall. | Recall as outcome. | No gate or correction. | Abstract |
| [An experimental comparison of handover methods](https://pubmed.ncbi.nlm.nih.gov/17394718/), Bhabra et al., 2007, doi 10.1308/003588407X168352 | Information loss over five simulated handovers. | A printed handout kept most information. | Does not test understanding. | Abstract |
| [Improving Handoff by Deliberate Cognitive Processing: Results from a Randomized Controlled Experimental Study](https://pubmed.ncbi.nlm.nih.gov/33637429/), van Heesch et al., 2021, doi 10.1016/j.jcjq.2020.11.008 | Residents plan contingencies, then recall. | A receiver task before recall. | No gate. | Abstract |
| [Similarity and accuracy of mental models formed during nursing handovers: A concept mapping approach](https://pubmed.ncbi.nlm.nih.gov/28595111/), Drach-Zahavy, Broyer, Dagan, 2017, doi 10.1016/j.ijnurstu.2017.05.009 | Compares concept maps of senders, receivers and experts. | Measures the gap. | Research only. | Abstract |
| [Resident Experiences With Implementation of the I-PASS Handoff Bundle](https://pubmed.ncbi.nlm.nih.gov/28638509/), Coffey et al., 2017, doi 10.4300/JGME-D-16-00616.1 | Focus groups. | Synthesis was the least used element. | Tests no software check. | Abstract |
| [Interactive questioning in critical care during handovers: a transcript analysis of communication behaviours by physicians, nurses and nurse practitioners](https://pubmed.ncbi.nlm.nih.gov/24336577/), Rayo et al., 2014, doi 10.1136/bmjqs-2013-002341 | Analyses questions asked by incoming clinicians. | Relevant to "query". | Nobody is quizzed in the abstract. | Abstract |
| [Admission handoff communications: clinician's shared understanding of patient severity of illness and problems](https://pubmed.ncbi.nlm.nih.gov/22130217/), Brannen et al., 2009, doi 10.1097/PTS.0b013e3181c029e5 | Compares residents' ratings and problem lists after handoff. | Low agreement on the most severe problem. | Measurement only. | Abstract |
| [Biased Language in Simulated Handoffs and Clinician Recall and Attitudes](https://pubmed.ncbi.nlm.nih.gov/39688867/), Wesevich et al., 2024, doi 10.1001/jamanetworkopen.2024.50172 | A recall question after each simulated handoff. | Recall questions on handoff content. | A research measure. Wording affected recall. | Abstract |
| [Patient care transitions from the emergency department to the medicine ward: evaluation of a standardized electronic signout tool](https://pubmed.ncbi.nlm.nih.gov/24737836/), Gonzalo et al., 2014, doi 10.1093/intqhc/mzu040 | eSignout with electronic responsibility acceptance. | Electronic acceptance is already used. | No comprehension check in the abstract. | Abstract |
| [Implementing online medication reconciliation at a large academic medical center](https://pubmed.ncbi.nlm.nih.gov/18792654/), Bails et al., 2008, doi 10.1016/s1553-7250(08)34063-x | Orders are blocked until reconciliation is done. | A hard stop at a care transition. | Checks completion only. | Abstract |
| [Clinical Shift-Handover System](https://github.com/Gurucharan-V/handover-system), Gurucharan-V, 2026 | Synthetic-data prototype with explicit acceptance, escalation and audit log. | Close to idea B. | Acceptance per patient, not per task. | README |
| [How to Write a Handoff in EPIC and End the Day (local resident guide)](https://adityasood.me/work/resources/EPIC%20Workflows/06%20How%20to%20Do%20a%20Handoff%20and%20Sign%20Out%20in%20EPIC.pdf), residency chiefs, 2026 | One site's sign-out steps. | The receiver assigns themselves as contact. | No check shown. Not Epic documentation. | Full text |

### 2.3 Other safety-critical fields

| Source (title, authors, year, link) | What it does | Closest overlap with us | What is left for us | Read |
|---|---|---|---|---|
| [DOE-STD-1038-93 Change Notice 1, Guide to Good Practices for Operations Turnover](https://www.energy.gov/sites/default/files/2026-05/DOE-STD-1038-93_Chg_Notice_1.pdf), US Department of Energy, 1993 and 1998; archived. Also a [copy of one section](https://nuclearpowerradiation.tpub.com/s1038cn1/Good-Practices-S1038Cn10017-17.htm). | Turnover guide. Risk-graded checklists. The off-going person hands over once satisfied the relief is "fully cognizant". Then acceptance is logged. | A manual gate on understanding and acceptance. The sender keeps responsibility until then. | The sender judges. No scored questions or software gate seen. It is "should" guidance. | Selected sections of full text |
| [Handoff strategies in settings with high consequences for failure: lessons for health care operations](https://www.interruptions.net/literature/Patterson-IntJQualHealthCare04.pdf), Patterson, Roth, Woods, Chow, Gomes, 2004, doi 10.1093/intqhc/mzh026 ([PubMed](https://pubmed.ncbi.nlm.nih.gov/15051706/)) | 21 strategies seen in space, nuclear, rail and ambulance settings. | Catalogue of receiver-side checks. Read-back was not observed during handoff updates. | No quiz or test among the strategies. | Selected sections of full text |
| [Appendix A. Standard Operating Practice (SOP) for the Transfer of Position Responsibility (FAA JO 7110.65BB, mirror)](https://pointsixtyfive.com/xenforo/wiki/711065_appendix_a/), FAA, 2026 change | Briefing, then explicit assumption of responsibility. | Questions must be resolved before acceptance. | The receiver judges their own understanding. | Full text, mirror only |
| [Conduct of Operations at Nuclear Power Plants, Specific Safety Guide SSG-76](https://www-pub.iaea.org/MTCD/Publications/PDF/PUB2032_web.pdf), IAEA, 2022 | Shift turnover guidance. | Acceptance before release (4.15). Incoming staff should not assume duties until "fully convinced" of an appropriate transfer (4.20). | No test of understanding found. Per position, not per task. | Selected paragraphs |
| [Standard Organization and Regulations of the U.S. Navy, duties of watches (extract in a training page)](https://www.tpub.com/maa/6.htm), US Navy via tpub.com, undated | The reliever may decline. The watch stander stays until properly relieved. | Decline without a gap. | No test. Not per task. | Full text of an old reproduction |
| [49 CFR 220.61, Radio transmission of mandatory directives](https://www.law.cornell.edu/cfr/text/49/220.61), Federal Railroad Administration | A radioed directive must be repeated and verified before action. | A binding receiver gate. | Read-back from a written copy. | Full section |
| [Effective Shift Handover - A Literature Review (HSE OTO 96 003)](https://humanfactors101.com/wp-content/uploads/2016/04/effective-shift-handover-a-literature-review.pdf), Lardner, 1996 | Review for the UK HSE. | Active receiver checking repaired misunderstandings (secondary evidence). | Conversational. No gate. | Selected sections |
| [Effective Shift Handover](https://process.honeywell.com/content/dam/process/en/documents/document-lists/doc_asm-consortium/white-papers/July%2031%202011%20-%20Effective%20Shift%20Handover.pdf), Plocher, Yin, Laberge, Thompson, Telner, 2011, doi 10.1007/978-3-642-21741-8_36 | Incoming operators get recall and probe questions. | Scored questions on handover facts. | A measure, not a gate. | Full text (final draft) |
| [Require acknowledgement for an order (OPEREX shift log help)](https://operex.eu/help/shift-log/instructions/mandatory-acknowledgement/), OPEREX, undated | Per-shift acknowledgement of standing orders. | Read and acknowledge. | It does not block. | Product page |

### 2.4 Task ownership and formal methods (idea B)

| Source (title, authors, year, link) | What it does | Closest overlap with us | What is left for us | Read |
|---|---|---|---|---|
| [Patterns for collaborative work in health care teams](https://pubmed.ncbi.nlm.nih.gov/21899990/), Grando, Peleg, Cuggia, Glasspool, 2011, doi 10.1016/j.artmed.2011.08.005 | Formal assignment and delegation patterns. The abstract reports proofs of responsibility and accountability properties, including exceptions. | Proved properties of clinical task transfer. | The abstract states no system-wide ownership rule. Full text not read. | Abstract |
| [Goal-based design pattern for delegation of work in health care teams](https://ebooks.iospress.nl/publication/13444), Grando, Peleg, Glasspool, 2010, doi 10.3233/978-1-60750-588-4-299 | Accept or not accept a task. Timeouts raise exceptions owned by the requester. | Very close to idea B. | One requester and provider per service. No query or override. | Full text |
| [Modelling and Implementation of Correct by Construction Healthcare Workflows](https://www.pure.ed.ac.uk/ws/files/24323720/Modelling_and_implementation_of_correct_by_construction_healthcare_workflows_1.pdf), Papapanagiotou, Fleuriot, 2015, doi 10.1007/978-3-319-15895-2_3 | Verified, running assignment and delegation workflows in a prototype that emulates part of a hospital with dummy data. | Responsibility tracked per clinical service. | No "no ownerless task" statement seen. | Selected passages |
| [Tracheostomy transfers: A case study in the application of formal methods to intra-hospital patient transfers](https://www.pure.ed.ac.uk/ws/files/28430418/Manatakietal_CBMS_2014_1.pdf), Manataki, Fleuriot, Papapanagiotou, 2014, doi 10.1109/CBMS.2014.50 | Verified workflows for ICU to theatre transfers. | Says properties of "each pattern" were verified. | Not a set of concurrent open tasks. | Relevant sections |
| [Rigorous process-based modelling of patterns for collaborative work in healthcare teams](https://doi.org/10.1109/cbms.2012.6266330), Papapanagiotou, Fleuriot, Grando, 2012 | Verified process models of the patterns. | Verified information flow. | No ownership rule in the abstract. | Abstract |
| [Formal verification of collaboration patterns in healthcare](https://doi.org/10.1080/0144929X.2013.824506), Papapanagiotou, Fleuriot, Behaviour & Information Technology 33(12), online 2013, issue 2014 | Framework with safety properties and exception handling. | Verified handover collaboration. | The abstract does not list the properties. | Abstract |
| [A Workflow-Driven Formal Methods Approach to the Generation of Structured Checklists for Intrahospital Patient Transfers](https://pubmed.ncbi.nlm.nih.gov/27305690/), Manataki, Fleuriot, Papapanagiotou, 2017, doi 10.1109/JBHI.2016.2579881 | Verified workflows turned into checklists. | Formal methods on transfer tasks. | Design-time only in the abstract. | Abstract |
| [User interface for managing medical data (US8326651B2)](https://patents.google.com/patent/US8326651B2/en), McLaren, Rodes II, Toups, 2012 | Role handoffs with accept, decline and confirm. | The role stays with the current holder until the handoff succeeds. Description only. | Per case role, not per task. No query. | Patent text (passages) |
| [Caregiver workload management (US20240395396A1)](https://patents.google.com/patent/US20240395396A1/en), Brough, Quinn, 2024 (application) | Accept or decline a task. A decline escalates and reassigns. | Per-task response in a clinical design. | No stated ownership rule. | Patent text (description passages) |
| [Medical patient data collaboration system (US9058635B1)](https://patents.google.com/patent/US9058635B1/en), Rybkin, 2015 | Tracks the responsible team and escalates unanswered messages. | Claimed handoff interface with escalation. | No per-task accept or decline seen. | Patent text (passages) |
| [Tools and methods for task management (US20070067772A1)](https://patents.google.com/patent/US20070067772A1/en), Bustamante, 2007 | Task negotiation. | The proposer keeps responsibility until receipt is acknowledged. | Not clinical. | Patent text (passages) |
| [Web Services - Human Task (WS-HumanTask) Specification Version 1.1](https://docs.oasis-open.org/bpel4people/ws-humantask-1.1-spec-cs-01.html), OASIS Committee Specification, 2010 | Workflow standard for human tasks. | Software "MUST ensure that at runtime at least one person" holds the ultimately responsible role. | Not clinical. A requirement, not a proof. A task can sit unclaimed. | Selected passages |
| [FHIR Resource Task (current build, not a published release)](https://build.fhir.org/task-definitions.html), HL7, accessed 24 December 2026; [status codes](https://build.fhir.org/codesystem-task-status.html) | Healthcare task resource. | Accept and reject per task. | Owner is optional. No ownership rule seen. | Selected passages |
| [FHIR R4 TaskStatus code system (Task resource)](https://hl7.org/fhir/R4/codesystem-task-status.html), HL7, 2019 | Status codes, including accepted and rejected. | A data standard for per-task response. | No "query" code. | Full page |
| [IHE PCC Technical Framework Supplement: 360 Exchange Closed Loop Referral (360X), Rev. 1.2](https://www.ihe.net/uploadedFiles/Documents/PCC/IHE_PCC_Suppl_360X.pdf), IHE, 2021 | The recipient must accept or decline a referral. | Acceptance marks responsibility. | Per referral. | Matching passages |
| [Annex 11 to the Convention on International Civil Aviation: Air Traffic Services (Fifteenth Edition)](https://www.bazl.admin.ch/dam/en/sd-web/q5pNzgbPZhc4/an11_cons.pdf), ICAO, 2018 | One controlling unit per flight. No transfer without consent. | The one-owner rule. | Flights, not clinical tasks. | Selected paragraphs |
| [EUROCONTROL Specification for On-Line Data Interchange (OLDI), Edition 6.0 (draft for public consultation)](https://www.eurocontrol.int/sites/default/files/2025-12/eurocontrol-specification-olid-6-0-for-public-consultation.pdf), EUROCONTROL, 2025 | Per-flight accept, counter-propose, reject and stand-by messages. | Maps closely to accept, decline and query. | Flights. No ownership check found in the sections read. | Selected sections |
| [Timely follow-up of abnormal diagnostic imaging test results in an outpatient setting: are electronic medical records achieving their potential?](https://pubmed.ncbi.nlm.nih.gov/19786677/), Singh et al., 2009, doi 10.1001/archinternmed.2009.263 | Tracks acknowledged alerts. | A caution: acknowledgement was not linked to better follow-up. | Acknowledgement was not task acceptance. | Abstract |

### 2.5 Evaluation of AI text and safeguards (idea C and contrast)

| Source (title, authors, year, link) | What it does | Closest overlap with us | What is left for us | Read |
|---|---|---|---|---|
| [Structured State Reconciliation for Human-AI Task Handover](https://arxiv.org/abs/2608.28907), Bishop, Stull, Crockett, Hayes, 2026 | Merges telemetry and free-text reports into handover state. | Handover content from structured data. | It does not observe a receiver. Not clinical. | Checked in round 1; read level not recorded |
| [LLM Judges Verify Presence, Not Absence: Omission Blindness in AI Clinical Notes and What Recovers It](https://arxiv.org/abs/2608.31016), Fox, Markham, Lail, Karotsieris, 2026; [OmissionBench data](https://huggingface.co/datasets/ComposoAI/OmissionBench) | 500 single-error note pairs. | A public injected-error clinical benchmark. | Note checking, not gates. | Abstract; dataset details from round 1 |
| [OmitEHR: Scalable Omission Detection in LLM-Generated Clinical Summaries](https://arxiv.org/abs/2611.19343), Lin, Welch, Seddighzadeh, Riley, Stoehr, Pipinos, Speron, Sage, Jain, Shah, Alsentzer, 2026 | Flags source sentences missing from LLM summaries. | Omission detection. | Summaries, not receivers. | Checked in round 1; read level not recorded |
| [Can LLM Judges Catch Unsafe Clinical Actions? A Fault-Injection Study](https://arxiv.org/abs/2611.33012), Ghafouri, 2026 | 416 faulty clinical agent trajectories in eight error categories. | Paired correct and faulty design, with a rule checker. | Agent actions, not handoff gates. | Abstract |
| [National Trends in the Safety Performance of Electronic Health Record Systems From 2009 to 2018](https://pubmed.ncbi.nlm.nih.gov/32469412/), Classen et al., 2020, doi 10.1001/jamanetworkopen.2020.5547 | 8,657 hospital-years of the Leapfrog order-entry test. | Planted dangerous inputs test a clinical safeguard. | Medication orders, not handoffs. | Abstract |
| [Relationship between medication event rates and the Leapfrog computerized physician order entry evaluation tool](https://pmc.ncbi.nlm.nih.gov/articles/PMC3715361/), Leung et al., 2013, doi 10.1136/amiajnl-2012-001549 | Describes the test. | Same. | The test scenarios are not published. | Tool description passages |

### 2.6 Evidence on evaluation, hard stops, overrides and time

| Source (title, authors, year, link) | What it does | Closest overlap with us | What is left for us | Read |
|---|---|---|---|---|
| [A systematic review of the literature on the evaluation of handoff tools: implications for research and practice](https://doi.org/10.1136/amiajnl-2012-001351), Abraham, Kannampallil, Patel, 2014 | Reviews 36 evaluation studies. | Shows how handoff tools are judged. | No accepted outcome measures. | Checked in round 1; rests largely on the abstract |
| [Evaluating Outcomes of Electronic Tools Supporting Physician Shift-to-Shift Handoffs: A Systematic Review](https://doi.org/10.4300/jgme-d-14-00205.1), Davis et al., 2015 | Reviews 37 studies of electronic tools. | Electronic handoff support. | Little patient outcome evidence. | Checked in round 1; rests largely on the abstract |
| [Use of structured handoff protocols for within-hospital unit transitions: a systematic review from Making Healthcare Safer IV](https://pubmed.ncbi.nlm.nih.gov/40306923/), McCarthy, Motala, Lawson, Shekelle, 2025, doi 10.1136/bmjqs-2024-018385 | Grades evidence on handoff tools. | Current outcome baseline. | The abstract mentions no gate. | Abstract |
| [Effects of the I-PASS Nursing Handoff Bundle on communication quality and workflow](https://pubmed.ncbi.nlm.nih.gov/28679836/), Starmer et al., 2017, doi 10.1136/bmjqs-2016-006224 | Observation and time-motion study in a paediatric ICU. | A reusable evaluation method. | No gate or recall test. | Abstract |
| [Large-scale implementation of the I-PASS handover system at an academic medical centre](https://pubmed.ncbi.nlm.nih.gov/28280074/), Shahian et al., 2017, doi 10.1136/bmjqs-2016-006195 | Hospital-wide rollout with observation scoring. | Adoption risk for a receiver step. | No software enforcement tested. | Abstract |
| [A Partially Structured Postoperative Handoff Protocol Improves Communication in 2 Mixed Surgical Intensive Care Units: Findings From the Handoffs and Transitions in Critical Care (HATRICC) Prospective Cohort Study](https://pubmed.ncbi.nlm.nih.gov/30499797/), Lane-Fall et al., 2020, doi 10.1097/SLA.0000000000003137 | Times and observes theatre to ICU transfers. | Time cost of added structure. | No comprehension check. | Abstract |
| [Efficacy and unintended consequences of hard-stop alerts in electronic health record systems: a systematic review](https://pubmed.ncbi.nlm.nih.gov/30239810/), Powers et al., 2018, doi 10.1093/jamia/ocy112 | Reviews 32 hard-stop studies. A hard stop blocks the action or needs a third party's override. | Our gate is a stop with an override. | A self-override may not meet their definition. No handoff gate in the abstract. | Abstract |
| [Unintended effects of a computerized physician order entry nearly hard-stop alert to prevent a drug interaction: a randomized controlled trial](https://pubmed.ncbi.nlm.nih.gov/20876410/), Strom et al., 2010, doi 10.1001/archinternmed.2010.324 | Trial of a nearly hard-stop prescribing alert. | Caution about blocking care. | Prescribing, not handoff. | Abstract |
| [Understanding and preventing wrong-patient electronic orders: a randomized controlled trial](https://pubmed.ncbi.nlm.nih.gov/22753810/), Adelman et al., 2013, doi 10.1136/amiajnl-2012-001055 | Tests an ID alert and ID re-entry. | Active input as a forcing function. | Identity, not understanding. | Abstract |
| [Medication-related clinical decision support alert overrides in inpatients](https://pubmed.ncbi.nlm.nih.gov/29092059/), Nanji et al., 2018, doi 10.1093/jamia/ocx115 | Measures override rates and appropriateness. | A method to audit our overrides. | Medication alerts only. | Abstract |
| [Appropriateness of Overridden Alerts in Computerized Physician Order Entry: Systematic Review](https://pubmed.ncbi.nlm.nih.gov/32706721/), Poly et al., 2020, doi 10.2196/15653 | Reviews 23 studies. | Report overrides by fact type. | Nothing on handoffs in the abstract. | Abstract |
| [Reduced Effectiveness of Interruptive Drug-Drug Interaction Alerts after Conversion to a Commercial Electronic Health Record](https://pubmed.ncbi.nlm.nih.gov/29766382/), Wright et al., 2018, doi 10.1007/s11606-018-4415-9 | Before and after study of alert acceptance. | Placing and grading a prompt may matter. | Does not test risk-scaled gates. | Abstract |

## 3. Evidence on evaluation, hard stops, overrides and time cost

Figures are from the sources. Quotation marks show their own words. None of these studies tested our gate.

### 3.1 How handoff tools have been evaluated

- [Abraham, Kannampallil and Patel, 2014](https://doi.org/10.1136/amiajnl-2012-001351): 36 studies. 42% quasi-experimental, 50% observational, 70% mainly survey-based, 53% used satisfaction measures. The authors note a "lack of universally accepted outcome and evaluation measures". Round 1 records that its search and that of Davis et al. ended in 2012 and 2014.
- [Davis et al., 2015](https://doi.org/10.4300/jgme-d-14-00205.1): 37 studies of electronic tools. 3 assessed patient outcomes, and 2 of those found significant improvements.
- [Agha-Mir-Salim et al., 2025](https://pubmed.ncbi.nlm.nih.gov/40743446/): "Most studies were in the pilot stage (33/53, 62%), while some described documented implementations (11/53, 21%)."
- [McCarthy et al., 2025](https://pubmed.ncbi.nlm.nih.gov/40306923/), doi 10.1136/bmjqs-2024-018385 (abstract): searched for evidence on 12 tools. Moderate certainty that I-PASS reduces medical errors and adverse events. Low certainty for SBAR.
- [Starmer et al., 2014](https://pubmed.ncbi.nlm.nih.gov/25372088/): 10,740 admissions. Medical errors fell 23% and preventable adverse events 30%.

### 3.2 What receivers retain

- Synthesis by receiver rose from "31% vs. 83%, p < .001" ([Starmer 2023](https://pubmed.ncbi.nlm.nih.gov/36326255/)).
- "Adoption of Synthesis (readback) has been challenging, with lower scores" ([Shahian et al., 2017](https://pubmed.ncbi.nlm.nih.gov/28280074/), doi 10.1136/bmjqs-2016-006195, abstract).
- The key information was not passed on "60% of the time" ([Chang 2010](https://pubmed.ncbi.nlm.nih.gov/20142285/)).
- Recall with SBAR rose from 43.4% to 52.6% (P=0.004). The gain was not significant against the comparison hospital ([Randmaa 2016](https://pubmed.ncbi.nlm.nih.gov/26760400/)).
- Printed handout kept 99% of information, note-taking 85.5%, verbal only 2.5% ([Bhabra 2007](https://pubmed.ncbi.nlm.nih.gov/17394718/)).
- Concept accuracy was 35% for incoming and 62% for outgoing nurses ([Drach-Zahavy 2017](https://pubmed.ncbi.nlm.nih.gov/28595111/)).
- In simulated crises, anaesthetists who read back an item were "8.27 (p<0.001)" times "more likely to know the information compared with no verbal response" ([Boyd 2014](https://pubmed.ncbi.nlm.nih.gov/25114268/)). This was observational.
- Deliberate processing gave more inferences (7.24 vs 3.22) but fewer correct idea units (21.1% vs 25.3%) ([van Heesch 2021](https://pubmed.ncbi.nlm.nih.gov/33637429/)).
- Incoming refinery operators recalled 51.06% with a structured logbook and 42.10% without. Probe accuracy was 48.57% to 56.43% ([Plocher 2011](https://process.honeywell.com/content/dam/process/en/documents/document-lists/doc_asm-consortium/white-papers/July%2031%202011%20-%20Effective%20Shift%20Handover.pdf)). Differences between logbooks were trends only.

### 3.3 Hard stops and forcing functions

- [Powers et al., 2018](https://pubmed.ncbi.nlm.nih.gov/30239810/), doi 10.1093/jamia/ocy112 (abstract): 32 studies. "Eleven studies reported on unintended consequences including avoidance of hard-stopped workflow, increased alert frequency, and delay to care. Hard stops were superior to soft stops in 3 of 4 studies." Outcomes improved in 79% of health-outcome and 88% of process-outcome evaluations.
- Their hard stop blocks the action or needs a third party's override. A gate that the receiver can override alone may not count.
- [Strom et al., 2010](https://pubmed.ncbi.nlm.nih.gov/20876410/), doi 10.1001/archinternmed.2010.324 (abstract): a nearly hard-stop prescribing alert gave the desired response in 57.2% vs 13.5%. The trial ended early. It "precipitated clinically important treatment delays in 4 patients who needed immediate drug therapy."
- [Adelman et al., 2013](https://pubmed.ncbi.nlm.nih.gov/22753810/), doi 10.1136/amiajnl-2012-001055 (abstract): re-entering patient ID reduced wrong-patient orders, "OR 0.60, 95% CI 0.50 to 0.71".
- [Bails et al., 2008](https://pubmed.ncbi.nlm.nih.gov/18792654/) (abstract): reconciliation compliance rose to 90% after a blocking function was introduced.

### 3.4 Overrides

- "Almost three-quarters of alerts were overridden, and 40% of the overrides were not appropriate." ([Nanji et al., 2018](https://pubmed.ncbi.nlm.nih.gov/29092059/), doi 10.1093/jamia/ocx115, abstract.)
- "The range of average override alerts was 46.2%-96.2%." Appropriate overrides ranged from 29.4% to 100% ([Poly et al., 2020](https://pubmed.ncbi.nlm.nih.gov/32706721/), doi 10.2196/15653, abstract).
- Acceptance of the most severe alerts went from 100% to 8.4% after a change of record system ([Wright et al., 2018](https://pubmed.ncbi.nlm.nih.gov/29766382/), doi 10.1007/s11606-018-4415-9, abstract). The authors say workflow factors probably predominate.
- Follow-up was lacking at similar rates for acknowledged and unacknowledged alerts: 7.3% vs 9.7%, P = .22 ([Singh 2009](https://pubmed.ncbi.nlm.nih.gov/19786677/)).

These are medication and imaging alerts. They are only an analogy for a handoff gate.

### 3.5 Time cost

- I-PASS, residents: oral handoff 2.4 and 2.5 minutes per patient, P=0.55 ([Starmer 2014](https://pubmed.ncbi.nlm.nih.gov/25372088/)).
- I-PASS, nurses: median 18.8 min vs 19.9 min, p=0.48 ([Starmer et al., 2017](https://pubmed.ncbi.nlm.nih.gov/28679836/), doi 10.1136/bmjqs-2016-006224, abstract). Some authors hold equity in the I-PASS Institute.
- Theatre to ICU: duration rose "from 4.1 ± 3.3 to 8.0 ± 3.9 minutes (P < 0.001)" across 165 transfers. Omissions fell from 4.7 to 3.7. ICU mortality and length of stay did not change ([Lane-Fall et al., 2020](https://pubmed.ncbi.nlm.nih.gov/30499797/), doi 10.1097/SLA.0000000000003137, abstract).
- We found no added-time figure for a comprehension gate. We must measure it.

## 4. The case against us

Three sceptics tried to break the ideas. All three gave the same verdicts.

| Idea | Sceptic 1 | Sceptic 2 | Sceptic 3 |
|---|---|---|---|
| A | obvious combination | obvious combination | obvious combination |
| B | obvious combination | obvious combination | obvious combination |
| C | narrow novelty | narrow novelty (limited confidence) | narrow novelty |

### 4.1 Sceptic 1: A is an assembly of published parts that point at each other

- PKAT (2014) suggested using receiver questions as a check before responsibility moves.
- shift-handoff-kit already refuses acceptance on a plain-code check.
- The sealed-plan publication hides content before the receiver responds.
- Comprehension answers already gate clinical steps (iPLEDGE, a Botswana trial).
- Remediation loops date from at least 1998.
- A skilled informatician could combine these without an inventive step.
- On B: role accept and decline (US8326651B2), a responsible person on every task (WS-HumanTask) and verified transfer (Grando; Papapanagiotou) are all published.
- On C: shift-handoff-kit already mutates good handoffs and feeds its gate wrong read-backs.

### 4.2 Sceptic 2: every mechanism exists, and it may be the wrong design

- quiz-gate already scales questions, points to source lines, asks a follow-up and records gaps, for code.
- Beskow (2017) tested "show the section, then ask an alternate item".
- One could take shift-handoff-kit, use closed questions, hide the screen and add review and retest. Each swap has a published reason.
- Checking understanding "supports, but does not authorise, transfer of responsibility" (Zhu et al.).
- Fixed-rule fact questions risk being what the quiz-gate author bans: answers "greppable in five seconds".
- People liked the strongest forcing designs least (Buçinca).
- On B: the same patent, WS-HumanTask, FHIR task states and the Grando and Papapanagiotou work cover the parts.
- On C: the Leapfrog test has long planted hazards, and shift-handoff-kit publishes inputs that must fail.

### 4.3 Sceptic 3: B restates known rules and C reuses a routine method

- On A: Handoff Quiz already builds rule-based questions from a sign-out and hides the sign-out. shift-handoff-kit already gates acceptance. US12325453B2 describes refusing handover after a wrong answer.
- A depends on dates. The four closest items appeared between 1 October and 15 December 2026. Without them, this sceptic would rate A "narrow novelty". Dated records of earlier work would support independent development, but would not change what is public now.
- On B: air traffic control requires one responsible unit and consent to transfer. WS-HumanTask keeps a responsible person on every task. Verified clinical delegation exists.
- On C: the Leapfrog test has used planted unsafe orders for years.

### 4.4 Other points against

- A printed handout kept 99% of information. A receiver who can read the handoff may not need to remember it.
- Recall is not understanding. A correct answer shows recall of the tested facts only.
- A gate may be skipped, gamed or resented. Residents used synthesis least, except when observed.
- Judging handover by rules may miss what makes it good (Ambe et al.). Their concern applies to compliance "if it is the sole metric of quality".

### 4.5 What survives

All points mean "not found in our searches".

- **A.** Only the exact combination survives. In a live clinician-to-clinician handoff: the handoff is hidden; normal acceptance is blocked until the check is passed, and a miss cannot be ticked away (an audited override and an admin reassignment remain); fixed rules make questions and keys from structured fields; and a miss shows the source line, then asks a different question on the same fact. We found no prior system that does all of this.
- Smaller parts that may also survive: a question count tied to patient risk, and miss patterns gathered across handoffs and returned to senders. Sceptics disagreed on how new these are.
- Do not present risk scaling, a logged override or showing misses to senders as new on their own.
- The stronger contribution would be evidence. Does the gate catch misses that open-book read-back does not? What does it cost in time? How often is it overridden or gamed? Does it measure more than short-term memory?
- **B.** An engineering result. A "query" state beside accept and decline, and an executable check of the ownership rule across all states of a shift handoff. Say what was checked, on which model and under which assumptions.
- **C.** A public resource, not a new method. It should work against gates other than our own. It needs correct cases to measure false blocks, and fault types drawn from real handoff failures.

Suggested wording: "In searches to 24 December 2026 we found no clinical handoff system that combines a hidden handoff, a hard block on responsibility, and rule-generated questions and keys."

## 5. Corrections to the earlier report

The first research round left both items unresolved. Both now check out.

**doi 10.2196/70358**

- "Technological Solutions to Improve Inpatient Handover in the Era of Artificial Intelligence: Scoping Review". Journal of Medical Internet Research 2025;27:e70358.
- Cite it as **Agha-Mir-Salim et al.**
- Authors in order: Louis Agha-Mir-Salim, Isabelle Rose Alberto, Nicole Rose Alberto, Leo Anthony Celi, Pia Gabrielle Alfonso, Rachel Hicklen, Katelyn Legaspi, Rajiv Hans Menghrajani, Faye Yu Ng, Patricia Therese Pile, Christopher M Sauer.
- Menghrajani is the eighth author, not the lead author.
- Source: [PubMed](https://pubmed.ncbi.nlm.nih.gov/40743446/). Read as an abstract.

**Ambe et al.**

- The paper exists. Aloha Hufana Ambe, Nathan Brown, Daniel Bodnar, Tobias Grundgeiger, Sean Rothwell, Ben Matthews, "Clinical Handover as Craft, Not Checklist", Emergency Medicine Australasia 38(2):e70247, April 2026, doi 10.1111/1742-6723.70247.
- It is an [opinion piece](https://pmc.ncbi.nlm.nih.gov/articles/PMC13051328/). It reports no new data.
- When quoting, start at "assess quality in context". An earlier extract joined two parts of a sentence.

## 6. How we searched and what we missed

### 6.1 What was done

- A first round, then seven search lanes (I-PASS and products, comprehension checks, industry, patents, task ownership, evidence, citation checks), then three sceptics.
- The seven lanes returned 98 source records. A checking pass marked 89 as verified and 9 as not verified.
- After merging repeats, the verified lane records cover 79 works.
- We added 4 works from the first round and 17 opened only by sceptics. One record that failed only on a missing DOI (Plocher) was also opened by a sceptic, so it is included with its corrected citation. That makes 101 works used.
- Tools included web search, PubMed, Crossref, OpenAlex, arXiv, Google Patents pages and GitHub.

### 6.2 Read only as an abstract

- **I-PASS and outcomes:** Starmer 2014, 2017 and 2023; McCarthy; Shahian; Agha-Mir-Salim; Stephens and Biswas.
- **Receiver research:** Pickering, Chang, Boyd, Randmaa, Bhabra, van Heesch, Drach-Zahavy, Coffey, Rayo, Brannen, Wesevich, Buçinca.
- **Hard stops and overrides:** Powers, Strom, Nanji, Poly, Wright, Adelman, Bails, Lane-Fall, Singh.
- **Ownership:** Grando 2011, Papapanagiotou 2012 and 2013/2014, Manataki 2017, Gonzalo.
- **Other:** Ghafouri, Fox, Classen, Chaisson, Politis.
- Abraham and Davis come from the first round, and rest largely on abstracts.

### 6.3 Not searched, or searched thinly

- No systematic patent classification or claim search. Chinese, Japanese and Korean patent coverage was thin.
- No Scopus, CINAHL or Google Scholar search.
- Vendor documentation behind logins, such as Epic and Oracle Health build guides.
- Non-English sources.
- Idea C had no dedicated lane search. Sceptic searches on it were short.
- An audited emergency override of a comprehension gate was not specifically searched.
- Papers citing PKAT were checked only in part, so a later build of its suggestion is not ruled out.

### 6.4 Lanes and access failures

- The material for this write-up lists no failed lane. All seven returned answers. Parts of some lanes did fail.
- Refused or blocked: NEJM Catalyst, AHRQ pages, faa.gov, the official Navy instruction, an Ideagen article, a medRxiv preprint, nrc.gov, an Edinburgh abstract page, and Moodle documentation.
- Not retrieved: full text of Powers, Grando 2011, the 2012 CBMS paper and an Oracle Health guide. A Southampton thesis and some NRC documents were not read.
- Rate limits: Semantic Scholar and OpenAlex.
- Some PubMed calls failed. One sceptic's GitHub searches all returned zero, so they show nothing.
- An unresolved lead on idea C: a GitHub issue about a maritime handover readiness benchmark returned "not found".

## Not verified

Do not cite these without checking them by hand.

**Records that failed the checking pass.** Most failed on citation details only, and the quoted text was found. The corrected citations are below.

- Commure, "Signing Out", classic documentation, undated: [link](https://docs.pro.commure.com/classic/communicate_with_providers/sign-out). No receiver acceptance step found. It does describe a visit reassignment function.
- TigerConnect, "Clinical Communication Guide: The 5 Most Vulnerable Patient Handoff Scenarios", 2018: [link](https://tigerconnect.com/wp-content/uploads/2022/01/ebook-Clinical-Communication-Guide-5-Patient-Handoff-scenarios.pdf).
- Schiavi et al., Mayo Clin Proc Innov Qual Outcomes 2023;7(1):9-19, doi 10.1016/j.mayocpiqo.2022.11.001: [link](https://pmc.ncbi.nlm.nih.gov/articles/PMC9762072/). Simulated handoffs with 25 scored retention questions.
- PowerDMS (NEOGOV), "Training Management Software for Public Safety": [link](https://www.powerdms.com/products/policy-management/training-management). A passing test score can be required before signature.
- Innovapptive, "Accept the Shift Handover Report": [link](https://docs.innovapptive.com/2605/mrounds_user_guide_operators/html/topics/mrounds_acknowledge_shift_handover_report.html). A round cannot start until the report is accepted.
- Psaltakis, ShiftTrained pre-shift training, updated 18 December 2026: [link](https://www.shifttrained.com/pre-shift-training). Restaurant pre-shift quiz.
- Dalal (PI), AHRQ grant final report 1R21HS018229 on emails for tests pending at discharge: [link](https://digital.ahrq.gov/sites/default/files/docs/publication/r21hs018229-dalal-final-report-2012.pdf). The earlier title given for it belonged to another project.
- Diablo Canyon watch relief procedure: [link](https://www.nrc.gov/docs/ML1708/ML17083A445.pdf). Access was refused, so its wording was never confirmed. Do not quote it.

**Claims that appeared only in lane summaries.** They are not used above. They include further override figures (van der Sijs 2006; Nanji 2014), a study of junk data in a mandatory field, a sign-out time study (Palma), I-PASS adherence audits from other sites, two small Hugging Face handoff datasets, and several recent LLM handover tools.

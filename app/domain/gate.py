"""Readiness gate (docs/PLAN.md section 3). Pure: no database, framework or clock.

evaluate(view, now) returns the findings for a handoff, BLOCK first, then by field.
A finding is identified by {code, field}; that pair is unique in one result.

Field names follow docs/API_CONTRACT.md: "summary", "facts[<id>].dose",
"items[<id>].due_date". The notes are "medication_changes", "pending_tests" and
"additional_notes". A finding about something absent uses "facts" or "items".

All text is compared after NFKC, casefold and splitting on spaces and punctuation.
Shorthand (PRN, STAT, NPO, q8h, BD, TDS, ...) is never flagged for being shorthand.

Placeholders
    A drug, dose, summary, reason or side of a contingency plan that only says
    "none", "n/a", "TBC", "unknown" or similar (BLANK) counts as empty. A drug,
    dose, summary or side of a plan that only points elsewhere ("as charted",
    "see drug chart", "as prescribed") is empty too.

Allergy entries
    An entry made only of negations and words about allergy recording in general
    ("Nil known drug allergies", "N.K.D.A.", "Denies allergies", "No adverse
    drug reactions reported"), optionally with a clause saying that was confirmed,
    lists no allergen. One other word ("except", a drug) keeps it as an entry.
    A closing remark that a drug is tolerated ("... (tolerates aspirin)",
    "... has tolerated aspirin", "... but aspirin OK") exempts that drug from that
    entry only; a negation in the remark ("not", "cannot", "poorly") or a "?"
    anywhere switches the exemption off.

Drug names
    ALIASES maps a few spellings, abbreviations and brands to one name. For
    START_AND_STOP amounts and trailing salt words are ignored (unless what is left
    is a metal ion, "potassium chloride"). A form word ("inhaler", "patch") is
    ignored when only one side has one, so inhaler to nebules is not flagged.
    Modified-release or coated forms stay distinct.

Vague wording (VAGUE_WORDING)
    Only the phrases in VAGUE_PHRASES, matched on word boundaries with spaces or
    hyphens between the words. "keep an eye patch" (drops, ...), "when able to
    <verb>" and "review soon after" are not flagged. Scanned: summary, the three
    notes, task title and description, contingency condition and action,
    medication reason.

Padded reason (MEDICATION_PADDED_REASON). A reason is padded when any of these holds:
    1. a word that is not a stopword and has no digit appears twice in a row with no
       punctuation between;
    2. it has at least 4 words that are not stopwords (numbers included) and no more
       than half of them are distinct;
    3. it has at least 2 such words, all the same, with no digit;
    4. nothing is left after removing the words of the drug name, the action words
       (ACTION_WORDS), STOPWORDS and FILLER_WORDS.
    There is no length threshold: "AKI" or "rash" is a reason.
    A reason that is blank (see Placeholders) counts as no reason.

PRN drug without an indication (PRN_NO_INDICATION)
    Applies to START, INCREASE and DECREASE when drug, dose, frequency, route or
    reason carries a PRN marker ("PRN", "SOS", "as/if/when needed", ...). An
    indication is a reason, or words after the marker ("PRN pain") or "for" or "if"
    before it ("for pain PRN"), that are not the drug name, timing, amount, form,
    route or prescribing words.

Free text without a structured entry
    A note is ignored if it only says nothing is there. A medication note needs to
    mention one structured drug or a distinctive word of its name. A test note needs
    a distinctive word of one LAB_TEST title (the whole title if every word in it is
    generic), and no conflicting imaging type or body site. A note that names one
    listed and one unlisted thing is not caught.
"""

import re
import unicodedata
from datetime import datetime, timezone
from typing import Any, Callable, Iterator, List, NamedTuple, Optional, Tuple

from app.domain.types import (
    ALLERGY, BLOCK, CONTINGENCY, HAS_ALLERGIES, MEDICATION, NONE_KNOWN, STABLE,
    UNKNOWN, UNSTABLE, WARN, WATCHER, Finding, HandoffView,
)

VAGUE_PHRASES = (
    "check soon", "check later", "review soon", "review later", "follow up soon",
    "follow up later", "monitor closely", "keep an eye", "keeping an eye",
    "see how it goes", "see how he goes", "see how she goes", "see how they go",
    "wait and see", "when possible", "if possible", "when able", "at some point",
    "in due course", "sort it out",
)

# ILLUSTRATIVE ONLY. This is not a clinical reference and is far from complete.
# A class name matches its members and a member matches its class name. Members of
# one class do not match each other, and classes do not match other classes.
# The same table links an ingredient to combination products that contain it.
DRUG_CLASSES = {
    ("penicillin", "penicillins"): (
        "amoxicillin", "ampicillin", "benzylpenicillin", "phenoxymethylpenicillin",
        "flucloxacillin", "cloxacillin", "dicloxacillin", "piperacillin",
        "co-amoxiclav", "amoxiclav", "augmentin", "tazocin"),
    ("cephalosporin", "cephalosporins"): (
        "cefalexin", "cephalexin", "cefazolin", "cefuroxime", "ceftriaxone"),
    ("sulfonamide", "sulfonamides", "sulphonamide", "sulphonamides", "sulfa", "sulpha"): (
        "sulfamethoxazole", "co-trimoxazole", "sulfadiazine", "sulfasalazine"),
    ("nsaid", "nsaids"): (
        "ibuprofen", "naproxen", "diclofenac", "ketorolac", "indomethacin", "aspirin"),
    ("amoxicillin",): ("co-amoxiclav", "amoxiclav", "augmentin"),
    ("sulfamethoxazole",): ("co-trimoxazole",),
    ("piperacillin",): ("tazocin",),
    ("trimethoprim",): ("co-trimoxazole",),
    ("codeine",): ("co-codamol",),
}

# ILLUSTRATIVE ONLY, like DRUG_CLASSES. Spellings, abbreviations and brands, each
# written without spaces or punctuation, mapped to the words used for matching.
ALIASES = {
    "frusemide": ("furosemide",), "amoxycillin": ("amoxicillin",), "pcn": ("penicillin",),
    "acetylsalicylicacid": ("aspirin",), "oramorph": ("morphine",),
    "kcl": ("potassium", "chloride"), "vit": ("vitamin",),
    "augmentin": ("coamoxiclav",), "amoxiclav": ("coamoxiclav",),
    "coamoxiclav": ("coamoxiclav",),
    "tazocin": ("piperacillin", "tazobactam"), "piptaz": ("piperacillin", "tazobactam"),
    "bactrim": ("cotrimoxazole",), "septrin": ("cotrimoxazole",),
    "tmpsmx": ("cotrimoxazole",), "trimethoprimsulfamethoxazole": ("cotrimoxazole",),
    "trimethoprimsulphamethoxazole": ("cotrimoxazole",),
}

STOPWORDS = frozenset("""a an and are as at be because been being by due for from had has have he
her his i in is it its of on or s she should so that the their them they this to was we were will
with""".split())

FILLER_WORDS = frozenset("""above advice advised appropriate better care change changed clinical
clinically condition continue decision doctor dose dosage dr drug good indicated indication
instruction instructions management medical medically medication medicine necessary need needed
needs order ordered orders patient patients per plan protocol pt reason required requirement
routine same standard team therapy treatment""".split())

ACTION_WORDS = frozenset("""start starts started starting restart restarted commence commenced
commencing begin begins began begun stop stops stopped stopping discontinue discontinued cease
ceased increase increases increased increasing reduction decrease decreases decreased decreasing reduce
reduced reducing hold holds held holding withhold withheld up down""".split())

# words around a drug name that are not the substance
# "\u03bcg" is what NFKC and casefold make of the micro sign
_UNITS = frozenset("""mg milligram milligrams mcg \u03bcg ug microgram micrograms nanogram nanograms
g gram grams kg ml l unit units iu""".split())
_AMOUNT = re.compile(r"\d+(?:" + "|".join(sorted(_UNITS, key=len, reverse=True)) + r")?")
_NOT_SUBSTANCE = _UNITS | frozenset("""iv po im sc oral tablet tablets tab tabs
capsule capsules cap caps injection inj infusion allergy allergies allergic drug drugs
antibiotic antibiotics prn sos""".split())

# form words, each mapped to one spelling
_FORMS = {word: forms.split()[0] for forms in (
    "inhaler inhalers", "neb nebs nebule nebules nebuliser nebulizer", "patch patches",
    "liquid syrup suspension solution elixir", "cream creams", "ointment", "gel",
    "drop drops", "spray sprays", "suppository suppositories", "sachet sachets",
    "pen pens", "vial vials", "ampoule ampoules", "powder",
) for word in forms.split()}

# a required text that holds only one of these is empty
BLANK = frozenset(("", "none", "nil", "na", "n a", "not applicable", "tbc", "tbd",
                   "to be confirmed", "unknown", "not known"))

# an allergy entry or a note that is only one of these says there is nothing; unlike
# BLANK it leaves out "TBC" and "unknown", which say something is still open
_NOT_THERE = frozenset(("", "none", "nil", "na", "n a", "not applicable"))

# an allergy entry made of these, with at least one negation, lists no allergen
_NEGATIONS = frozenset("no nil none nka nkda nkfa denies denied".split())
_NO_ALLERGY_WORDS = _NEGATIONS | frozenset("""known drug drugs medication medications medicine
medicines food or and to any of date allergy allergies allergic intolerance intolerances adverse
reaction reactions reported documented recorded confirmed""".split())
# a further clause that only says how that was established
_CONFIRMED = frozenset("confirmed checked verified".split())
_CONFIRMING_WORDS = _CONFIRMED | frozenset(
    "with by on at patient pt family relative nurse gp admission today".split())

# a note made of these, with at least one negation or "unchanged", says nothing is there
_NOTHING = frozenset("no nil none nothing unchanged na".split())
_NOTHING_WORDS = _NOTHING | frozenset("""not applicable new change changes to of note regular
usual current meds medication medications medicines drugs test tests pending outstanding at
present currently today this shift""".split())

# entries after one of these say which drug is tolerated
_PUNCTUATION_BREAK = r"[(;,]|\s[-\u2013\u2014]\s"
_HAS_TOLERATED = r"(?:(?:has|have|had) )?(?:previously )?"
# the last alternative lets the verb start the remark with no punctuation
_TOLERANCE_BREAK = re.compile(
    _PUNCTUATION_BREAK + r"|\bbut\b|(?P<verb> (?=" + _HAS_TOLERATED + r"tolerat))")
_TOLERATED = re.compile(
    r"(?:" + _HAS_TOLERATED + r"(?:tolerates|tolerated|tolerating|can take|can have) "
    r"(?P<a>[^();]+)|(?P<b>[^();,]+?) (?:is )?(?:ok|okay|fine|tolerated))")
_NOT_TOLERATED = frozenset("""not no never cannot cant t unable poorly badly intolerant unsure
unknown unclear uncertain whether if query possibly nor stopped failed doesnt didnt hasnt
havent isnt wasnt""".split())

_GENERIC_DRUG_WORDS = frozenset("""acid calcium chloride hydrochloride magnesium phosphate
potassium sodium sulfate sulphate vitamin""".split())

_SALTS = frozenset("""sulfate sulphate tartrate succinate hydrochloride hcl sodium potassium
maleate besylate besilate mesylate mesilate tosylate tosilate citrate fumarate hemifumarate
phosphate acetate monohydrate dihydrate trihydrate""".split())

_IONS = frozenset("sodium potassium magnesium calcium ferrous ferric zinc ammonium".split())

_INSULINS = frozenset("glargine aspart lispro detemir degludec isophane glulisine".split())

_GENERIC_TEST_WORDS = frozenset("""a and the of for to in on at test pending check repeat result
lab level blood serum sample urine am pm today tomorrow day morning follow up chase review send
report scan""".split())

# runs of words that name one test
_TEST_NAMES = {
    ("full", "blood", "count"): ("fbc",), ("u", "es"): ("ue",), ("u", "e"): ("ue",),
    ("x", "ray"): ("xray",), ("cxr",): ("chest", "xray"), ("trop",): ("troponin",),
    ("k",): ("potassium",),
}

_IMAGING_SYNONYMS = {
    ("ultrasound",): ("uss",), ("abdominal",): ("abdomen",), ("brain",): ("head",),
}

_MODALITIES = frozenset("ct mri xray uss echo ecg".split())
_SITES = frozenset("head neck chest abdomen pelvis spine".split())

_PRN = re.compile(
    r"\b(?:prn|p\.r\.n\.?|sos|(?:as|if|when)[\s\-]+(?:needed|required|necessary))(?!\w)")
_DOSING_WORDS = frozenset("""max maximum up to daily hourly hour hours hr hrs h times time dose doses
day days week weeks mg mcg g ml in per q od bd bid tid tds qds qid nocte mane stat hrly every
each weekly monthly night morning evening noon bedtime after before meals food iv po im sc pr sl
oral mouth via neb inhaled topical only and not once twice thrice one two three four five six
seven eight nine ten twelve directed prescribed charted see chart tablet tablets tab tabs capsule
capsules puff puffs drops spray sachet patch suppository sublingual buccal rectal nasal
intranasal transdermal subcutaneous intravenous intramuscular unit units microgram micrograms
milligrams gram grams minutes mins apart between interval needed required necessary""".split()
) | _UNITS | frozenset(_FORMS) | frozenset("""orally intravenously subcutaneously topically
sublingually rectally nasally nebulised inhalation nightly regularly bed overnight""".split())
# a required text made only of this points elsewhere and states nothing
_POINTER = re.compile(
    r"(?:(?:as|per|see|refer|to|on|in) )+(?:(?:the|drug|medication|med) )*"
    r"(?:charted|chart|prescribed|directed|notes|mar|kardex)|charted")
# words that are no indication in a reason either, on top of the above
_NOT_INDICATION = frozenset("new reduced step".split())

# what may not follow a vague phrase for it to count as one
_UNLESS_FOLLOWED_BY = {
    "keep an eye": r"[\s\-]+(?:patch|pad|shield|drops?|ointment)\b",
    "keeping an eye": r"[\s\-]+(?:patch|pad|shield|drops?|ointment)\b",
    "when able": r"\s+to\s+[a-z]",
    "review soon": r"\s+after\b",
}

_VAGUE = re.compile(r"\b(" + "|".join(
    r"[\s\-]+".join(p.split()) + r"\b" +
    (f"(?!{_UNLESS_FOLLOWED_BY[p]})" if p in _UNLESS_FOLLOWED_BY else "")
    for p in VAGUE_PHRASES) + r")")


# ---------- reading odd input ----------

def _text(value: Any) -> str:
    """value as a string; "" for anything that is not text or a number."""
    if isinstance(value, str):
        return value
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        try:
            return str(value)
        except ValueError:  # an integer too long to print
            return ""
    return ""


def _fold(value: Any) -> str:
    return unicodedata.normalize("NFKC", _text(value)).casefold()


def _words(value: Any) -> List[str]:
    """Runs of letters, marks and digits, so non-Latin scripts stay whole."""
    return "".join(
        c if unicodedata.category(c)[0] in "LMN" else " " for c in _fold(value)).split()


def _blank(value: Any) -> bool:
    text = " ".join(_words(value))
    # an arrow or a sign makes "na" sodium, not "not applicable"
    if text == "na" and any(unicodedata.category(c) == "Sm" or c in "-\u2191\u2193"
                            for c in _fold(value)):
        return False
    return text in BLANK


def _unfilled(value: Any) -> bool:
    """For a required text: blank, or only a pointer such as "as charted"."""
    return _blank(value) or bool(_POINTER.fullmatch(" ".join(_words(value))))


def _says_no_allergy(value: Any) -> bool:
    """No words, or every clause is a negation about allergies in general."""
    if " ".join(_words(value)) in _NOT_THERE:
        return True
    text = _fold(value)
    # "N.K.D.A." is one word
    text = re.sub(r"\b(?:[a-z]\.\s?){2,}",
                  lambda m: m.group().replace(".", "").replace(" ", "") + " ", text)
    negated = False
    for clause in re.split(r"[.;,]", text):
        rest = set()
        # brackets and dashes only set a confirmation apart; "allergies - none" is one
        for words in map(set, map(_words, re.split(r"[()]|\s[-\u2013\u2014]\s", clause))):
            if not (_CONFIRMED & words and words <= _CONFIRMING_WORDS):
                rest |= words
        if not rest <= _NO_ALLERGY_WORDS or (rest and not _NEGATIONS & rest):
            return False
        negated = negated or bool(rest)
    return negated


def _says_nothing(value: Any) -> bool:
    """A note with no words, or whose every sentence or clause says nothing is there."""
    text = " ".join(_words(value))
    if text in _NOT_THERE or text == "no":
        return True
    clauses = [set(words) for words in map(_words, re.split(r"[.;,]", _fold(value))) if words]
    return all(_NOTHING & words and words <= _NOTHING_WORDS for words in clauses)


def _enum(value: Any) -> str:
    return _text(value).strip().upper()


def _when(value: Any) -> Optional[datetime]:
    """Naive UTC, or None if value is not a usable datetime."""
    if not isinstance(value, datetime):
        return None
    if value.utcoffset() is None:
        return value.replace(tzinfo=None)
    try:
        return value.astimezone(timezone.utc).replace(tzinfo=None)
    except (OverflowError, ValueError):
        return None


def _short(value: Any) -> str:
    text = " ".join(_text(value)[:200].split())
    return text if len(text) <= 60 else text[:57] + "..."


# ---------- drug matching ----------

def _rename(words: List[str], names: dict, longest: int = 3) -> List[str]:
    """words with each run found in names (longest first) replaced."""
    out, i = [], 0
    while i < len(words):
        for n in range(min(longest, len(words) - i), 0, -1):
            found = names.get(tuple(words[i:i + n]))
            if found is None:
                found = names.get("".join(words[i:i + n]))
            if found is not None:
                out += found
                i += n
                break
        else:
            out.append(words[i])
            i += 1
    return out


def _drug_words(value: Any) -> List[str]:
    return _rename(_words(value), ALIASES)


def _substance(value: Any) -> List[str]:
    return _drug_words(" ".join(
        w for w in _words(value)
        if w not in _NOT_SUBSTANCE and not _AMOUNT.fullmatch(w)))


def _identity(value: Any) -> Tuple[str, frozenset]:
    """For START_AND_STOP: the name without trailing salt and form words, and the forms."""
    words, forms = _substance(value), set()
    while len(words) > 1:
        if words[-1] in _FORMS:
            forms.add(_FORMS[words[-1]])
        elif not (words[-1] in _SALTS and words[-2] not in _IONS):
            break
        words = words[:-1]
    return "".join(words), frozenset(forms)


def _spans(words: List[str]) -> set:
    """Every run of up to 4 words, joined, so "co-amoxiclav" equals "coamoxiclav"."""
    return {"".join(words[i:j]) for i in range(len(words))
            for j in range(i + 1, min(i + 4, len(words)) + 1)}


def _same_substance(a: "_Name", b: "_Name") -> bool:
    return bool(a.key and b.key) and (
        a.key == b.key or a.key in b.spans or b.key in a.spans)


_CLASSES = tuple(
    (frozenset("".join(_drug_words(n)) for n in names),
     frozenset("".join(_drug_words(m)) for m in members))
    for names, members in DRUG_CLASSES.items())


def _class_match(a: "_Name", b: "_Name") -> bool:
    return any((a.spans & names and b.spans & members)
               or (b.spans & names and a.spans & members) for names, members in _CLASSES)


class _Name(NamedTuple):
    """A drug or allergen: its words joined, and every run of words within it."""
    key: str
    spans: frozenset


def _name(value: Any) -> _Name:
    words = _substance(value)
    return _Name("".join(words), frozenset(_spans(words)))


def _allergen(value: Any) -> Tuple[_Name, frozenset]:
    """The allergen in an entry, and the keys of drugs the entry says are tolerated."""
    text = " ".join(_fold(value).split())
    if len(text) <= 200 and "?" not in text:
        for cut in _TOLERANCE_BREAK.finditer(text):
            tail = text[cut.end():].strip(" .)")
            found = _TOLERATED.fullmatch(tail)
            if not found:
                continue
            said = tail
            if cut["verb"]:  # "never tolerated x": the negation is before the cut
                said = re.split(_PUNCTUATION_BREAK, text[:cut.start()])[-1] + " " + tail
            main = _name(text[:cut.start()])
            # a list of tolerated drugs is only read inside brackets
            listed = found["a"] or found["b"]
            if (main.key and not _NOT_TOLERATED & set(_words(said))
                    and ("," not in listed or cut.group() == "(")):
                drugs = re.split(r",|\band\b|&", listed)
                return main, frozenset(_name(d).key for d in drugs) - {""}
    return _name(value), frozenset()


# ---------- reasons ----------

def _informative(reason: str, drug: Any) -> List[str]:
    skip = STOPWORDS | FILLER_WORDS | ACTION_WORDS | set(_words(drug))
    return [w for w in _words(reason) if w not in skip]


def _is_padded(reason: str, drug: Any) -> bool:
    for part in re.split(r"[,;:.!?()\[\]/]+|\s[-\u2013\u2014]+\s", _fold(reason)):
        plain = [None if w in STOPWORDS or any(c.isdigit() for c in w) else w
                 for w in _words(part)]
        if any(a is not None and a == b for a, b in zip(plain, plain[1:])):
            return True
    content = [w for w in _words(reason) if w not in STOPWORDS]
    if len(content) >= 4 and len(set(content)) * 2 <= len(content):
        return True
    if len(content) >= 2 and len(set(content)) == 1 and not any(c.isdigit() for c in content[0]):
        return True
    return not _informative(reason, drug)


def _says_what_for(text: str, drug: Any) -> bool:
    skip = (_DOSING_WORDS | _NOT_INDICATION | STOPWORDS | FILLER_WORDS | ACTION_WORDS
            | BLANK | set(_words(drug)))
    # "p.o." and "b.d." are one word each
    text = re.sub(r"\b[a-z](?:\.[a-z])+\b\.?", lambda m: m.group().replace(".", ""), _fold(text))
    return any(w not in skip and not any(c.isdigit() for c in w) for w in _words(text))


def _inline_indication(text: str, drug: Any) -> bool:
    """Words after the PRN marker, or after a "for" or "if" that precedes it."""
    marker = _PRN.search(text)
    if not marker:
        return False
    before = re.split(r"\b(?:for|if)\b", text[:marker.start()], maxsplit=1)
    return (_says_what_for(text[marker.end():], drug)
            or (len(before) == 2 and _says_what_for(before[1], drug)))


# ---------- the parsed view ----------

class _Med(NamedTuple):
    field: str
    drug: str
    substance: _Name
    distinctive: frozenset  # words of the drug name
    identity: Tuple[str, frozenset]  # name without salt and form, and the forms
    action: str  # "" if missing or unrecognised
    dose: str
    route: str
    frequency: str
    reason: str


class _Task(NamedTuple):
    field: str
    title: str
    description: str
    item_type: str
    due: Optional[datetime]
    owner_active: bool
    done: bool


class _Ctx(NamedTuple):
    view: HandoffView
    now: datetime
    severity: str
    allergy_status: str
    deadline: Optional[datetime]
    meds: List[_Med]
    allergens: List[Tuple[str, _Name, frozenset]]  # label, allergen, tolerated
    contingencies: List[Tuple[str, str, str]]  # field, condition, action
    tasks: List[_Task]


def _parse(view: HandoffView, now: datetime) -> _Ctx:
    meds, allergens, contingencies, tasks = [], [], [], []
    for fact in view.facts or ():
        payload = getattr(fact, "payload", None)
        get = payload.get if hasattr(payload, "get") else (lambda key: None)
        kind = _enum(getattr(fact, "kind", None))
        name = f"facts[{getattr(fact, 'id', '')}]"
        if kind == MEDICATION:
            action = _enum(get("action"))
            meds.append(_Med(
                name, _text(get("drug")).strip(), _name(get("drug")),
                frozenset(w for w in _substance(get("drug")) if len(w) > 1)
                - _GENERIC_DRUG_WORDS,
                ("", frozenset()) if _unfilled(get("drug")) else _identity(get("drug")),
                action if action in ("START", "STOP", "INCREASE", "DECREASE", "HOLD") else "",
                _text(get("dose")), _text(get("route")), _text(get("frequency")),
                _text(get("reason"))))
        elif kind == ALLERGY:
            substance = get("substance")
            if not _says_no_allergy(substance):
                allergens.append((_short(substance), *_allergen(substance)))
        elif kind == CONTINGENCY:
            contingencies.append((name, _text(get("condition")), _text(get("action"))))
    for task in view.tasks or ():
        if task is None:
            continue
        tasks.append(_Task(
            f"items[{getattr(task, 'id', '')}]", _text(getattr(task, "title", None)),
            _text(getattr(task, "description", None)),
            _enum(getattr(task, "item_type", None)), _when(getattr(task, "due_date", None)),
            getattr(task, "owner_active", True) is not False,
            getattr(task, "done", False) is True))
    severity = _enum(view.illness_severity)
    status = _enum(view.allergy_status)
    return _Ctx(
        view, _when(now),
        severity if severity in (STABLE, WATCHER, UNSTABLE) else "",
        status if status in (NONE_KNOWN, HAS_ALLERGIES) else UNKNOWN,
        _when(view.follow_up_deadline), meds, allergens, contingencies, tasks)


def _has_plan(ctx: _Ctx) -> bool:
    return any(not _unfilled(cond) and not _unfilled(action)
               for _, cond, action in ctx.contingencies)


# ---------- rules: each yields (field, message, fix) ----------

Hit = Tuple[str, str, str]


def _no_severity(c: _Ctx) -> Iterator[Hit]:
    if not c.severity:
        yield ("illness_severity", "Illness severity is not set.",
               "Choose stable, watcher or unstable.")


def _empty_summary(c: _Ctx) -> Iterator[Hit]:
    if _unfilled(c.view.summary):
        yield "summary", "The summary is empty.", "Write what is going on with the patient."


def _allergy_unknown(c: _Ctx) -> Iterator[Hit]:
    if c.allergy_status == UNKNOWN:
        yield ("allergy_status", "Allergy status is unknown.",
               "Record no known allergies, or list the allergies.")


def _allergy_none_listed(c: _Ctx) -> Iterator[Hit]:
    if c.allergy_status == HAS_ALLERGIES and not c.allergens:
        yield ("allergy_status", "The patient has allergies but none is listed.",
               "List each allergy.")


def _allergy_contradiction(c: _Ctx) -> Iterator[Hit]:
    if c.allergy_status == NONE_KNOWN and c.allergens:
        yield ("allergy_status", "Marked no known allergies, but allergies are listed.",
               "Correct the status or remove the entries.")


def _no_deadline(c: _Ctx) -> Iterator[Hit]:
    if c.deadline is None:
        yield ("follow_up_deadline", "There is no follow-up deadline.",
               "Set when the next review is due.")


def _deadline_past(c: _Ctx) -> Iterator[Hit]:
    if c.deadline is not None and c.deadline <= c.now:
        yield ("follow_up_deadline", "The follow-up deadline is not in the future.",
               "Set a later time.")


def _medication_incomplete(c: _Ctx) -> Iterator[Hit]:
    for m in c.meds:
        if _unfilled(m.drug):
            yield f"{m.field}.drug", "A medication change names no drug.", "Name the drug."
        if not m.action:
            yield (f"{m.field}.action", "A medication change has no action.",
                   "Choose start, stop, increase, decrease or hold.")


def _dose_missing(c: _Ctx) -> Iterator[Hit]:
    for m in c.meds:
        if m.action in ("START", "INCREASE") and _unfilled(m.dose):
            yield (f"{m.field}.dose", f"No dose for {_short(m.drug) or 'the drug'}.",
                   "Give the dose.")


def _lab_no_due_date(c: _Ctx) -> Iterator[Hit]:
    for t in c.tasks:
        if t.item_type == "LAB_TEST" and not t.done and t.due is None:
            yield (f"{t.field}.due_date", f"Test '{_short(t.title)}' has no due date.",
                   "Say when the result is needed.")


def _task_due_past(c: _Ctx) -> Iterator[Hit]:
    for t in c.tasks:
        if not t.done and t.due is not None and t.due < c.now:
            yield (f"{t.field}.due_date", f"Task '{_short(t.title)}' is due in the past.",
                   "Set a new time or mark it done.")


def _receiver_inactive(c: _Ctx) -> Iterator[Hit]:
    if c.view.receiver_active is False:
        yield "receiver_id", "The receiver is not an active user.", "Choose another receiver."


def _owner_inactive(c: _Ctx) -> Iterator[Hit]:
    for t in c.tasks:
        if not t.done and not t.owner_active:
            yield (f"{t.field}.owner_id",
                   f"The owner of '{_short(t.title)}' is not an active user.",
                   "Ask an admin to reassign the task.")


def _drug_allergy(c: _Ctx) -> Iterator[Hit]:
    for m in c.meds:
        if m.action not in ("START", "INCREASE"):
            continue
        for label, allergen, tolerated in c.allergens:
            if m.substance.key in tolerated:
                continue
            if _same_substance(m.substance, allergen) or _class_match(m.substance, allergen):
                yield (f"{m.field}.drug",
                       f"{_short(m.drug)} conflicts with the listed allergy to {label}.",
                       "Change the drug or correct the allergy list.")
                break


def _start_and_stop(c: _Ctx) -> Iterator[Hit]:
    started = {}
    for m in c.meds:
        if m.action == "START":
            started.setdefault(m.identity[0], []).append(m.identity[1])
    for m in c.meds:
        name, forms = m.identity
        if m.action == "STOP" and name and any(
                not forms or not other or forms == other for other in started.get(name, ())):
            yield (f"{m.field}.action", f"{_short(m.drug)} is both started and stopped.",
                   "Keep one entry, or record a change of dose.")


def _no_contingency(c: _Ctx) -> Iterator[Hit]:
    if c.severity in (WATCHER, UNSTABLE) and not _has_plan(c):
        yield ("facts", f"A {c.severity.lower()} patient has no contingency plan.",
               "Add what to watch for and what to do.")


def _stable_no_contingency(c: _Ctx) -> Iterator[Hit]:
    if c.severity == STABLE and not _has_plan(c):
        yield "facts", "There is no contingency plan.", "Add one, or say why none is needed."


def _no_reason(c: _Ctx) -> Iterator[Hit]:
    for m in c.meds:
        if _blank(m.reason):
            yield (f"{m.field}.reason", f"No reason for the change to {_short(m.drug)}.",
                   "Say why.")


def _padded_reason(c: _Ctx) -> Iterator[Hit]:
    for m in c.meds:
        if not _blank(m.reason) and _is_padded(m.reason, m.drug):
            yield (f"{m.field}.reason",
                   f"The reason for {_short(m.drug)} is repeated or says nothing new.",
                   "Give the clinical reason, for example the result or symptom behind it.")


def _vague_wording(c: _Ctx) -> Iterator[Hit]:
    view = c.view
    texts = [("summary", view.summary), ("medication_changes", view.medication_notes),
             ("pending_tests", view.pending_test_notes),
             ("additional_notes", view.additional_notes)]
    for t in c.tasks:
        texts += [(f"{t.field}.title", t.title), (f"{t.field}.description", t.description)]
    for field, condition, action in c.contingencies:
        texts += [(f"{field}.condition", condition), (f"{field}.action", action)]
    texts += [(f"{m.field}.reason", m.reason) for m in c.meds]
    for field, text in texts:
        found = _VAGUE.search(_fold(text))
        if found:
            yield (field, f"Vague wording: '{' '.join(found.group(1).split())[:40]}'.",
                   "Say what, when and at what threshold.")


def _no_tasks(c: _Ctx) -> Iterator[Hit]:
    if not c.tasks:
        yield "items", "The handoff has no tasks.", "Add the work still to be done, if any."


def _task_after_deadline(c: _Ctx) -> Iterator[Hit]:
    for t in c.tasks:
        if not t.done and t.due and c.deadline and t.due > c.deadline:
            yield (f"{t.field}.due_date",
                   f"Task '{_short(t.title)}' is due after the follow-up deadline.",
                   "Move the task or the deadline.")


def _prn_no_indication(c: _Ctx) -> Iterator[Hit]:
    for m in c.meds:
        if m.action in ("STOP", "HOLD"):
            continue
        texts = [_fold(x) for x in (m.drug, m.dose, m.frequency, m.route, m.reason)]
        if not any(_PRN.search(x) for x in texts):
            continue
        said = _says_what_for(_PRN.sub(" ", texts[-1]), m.drug)
        if not said and not any(_inline_indication(x, m.drug) for x in texts):
            yield (f"{m.field}.reason", f"PRN {_short(m.drug)} has no indication.",
                   "Say what it is to be given for.")


def _mentions(words: List[str], spans: set, med: _Med) -> bool:
    if med.substance.key in spans:
        return True
    found = med.distinctive & set(words)
    # "insulin" alone does not cover a note about a different insulin
    if found == {"insulin"} and set(words) & _INSULINS - med.distinctive:
        return False
    return bool(found)


def _medication_notes(c: _Ctx) -> Iterator[Hit]:
    if _says_nothing(c.view.medication_notes):
        return
    words = _drug_words(c.view.medication_notes)
    spans = _spans(words)
    if not any(_mentions(words, spans, m) for m in c.meds):
        yield ("medication_changes",
               "The medication note matches no structured medication change.",
               "Add each change as a structured entry.")


def _singular(word: str) -> str:
    if word in ("bloods", "labs"):  # as a plural these name the test
        return word
    return word[:-1] if len(word) > 2 and word.endswith("s") and word[-2] != "s" else word


def _test_words(value: Any) -> List[str]:
    """Words of a test name or note, with plurals and common short forms evened out."""
    words = _rename(_rename(_words(value), _TEST_NAMES), _IMAGING_SYNONYMS)
    return [_singular(w) for w in words]


def _covers(note: List[str], title: List[str]) -> bool:
    for kind in (_MODALITIES, _SITES):
        ours, theirs = kind & set(note), kind & set(title)
        if ours and theirs and not ours & theirs:
            return False
    distinctive = {w for w in title if len(w) > 1 and not w.isdigit()} - _GENERIC_TEST_WORDS
    if distinctive:
        return bool(distinctive & set(note))
    return bool(title) and f" {' '.join(title)} " in f" {' '.join(note)} "


def _pending_test_notes(c: _Ctx) -> Iterator[Hit]:
    if _says_nothing(c.view.pending_test_notes):
        return
    note = _test_words(c.view.pending_test_notes)
    if not any(_covers(note, _test_words(t.title))
               for t in c.tasks if t.item_type == "LAB_TEST"):
        yield ("pending_tests", "The pending test note matches no lab test task.",
               "Add each pending test as a lab test task.")


class Rule(NamedTuple):
    code: str
    level: str
    reason: str
    check: Callable[[_Ctx], Iterator[Hit]]


RULES: Tuple[Rule, ...] = (
    Rule("NO_SEVERITY", BLOCK, "The receiver needs to know how sick the patient is.",
         _no_severity),
    Rule("EMPTY_SUMMARY", BLOCK, "A handoff without a summary hands over nothing.",
         _empty_summary),
    Rule("ALLERGY_UNKNOWN", BLOCK, "Allergy status must be established.", _allergy_unknown),
    Rule("ALLERGY_NOT_LISTED", BLOCK, "Saying there are allergies requires naming them.",
         _allergy_none_listed),
    Rule("ALLERGY_CONTRADICTION", BLOCK, "No known allergies cannot come with a list.",
         _allergy_contradiction),
    Rule("NO_DEADLINE", BLOCK, "The next review needs a time.", _no_deadline),
    Rule("DEADLINE_PAST", BLOCK, "A deadline that has passed cannot be met.", _deadline_past),
    Rule("MEDICATION_INCOMPLETE", BLOCK, "A change needs a drug and an action.",
         _medication_incomplete),
    Rule("DOSE_MISSING", BLOCK, "A started or increased drug needs a dose.", _dose_missing),
    Rule("LAB_NO_DUE_DATE", BLOCK, "A pending test needs a time to be chased.",
         _lab_no_due_date),
    Rule("TASK_DUE_PAST", BLOCK, "An open task due in the past is wrong or overdue.",
         _task_due_past),
    Rule("RECEIVER_INACTIVE", BLOCK, "An inactive user cannot take over.", _receiver_inactive),
    Rule("OWNER_INACTIVE", BLOCK, "An inactive user cannot do a task.", _owner_inactive),
    Rule("DRUG_ALLERGY", BLOCK, "A started or increased drug matches a listed allergy.",
         _drug_allergy),
    Rule("START_AND_STOP", BLOCK, "The same drug is both started and stopped.",
         _start_and_stop),
    Rule("NO_CONTINGENCY", BLOCK, "A watcher or unstable patient needs a plan.",
         _no_contingency),
    Rule("STABLE_NO_CONTINGENCY", WARN, "Even stable patients can change.",
         _stable_no_contingency),
    Rule("MEDICATION_NO_REASON", WARN, "A change without a reason is hard to review.",
         _no_reason),
    Rule("MEDICATION_PADDED_REASON", WARN, "A padded reason explains nothing.",
         _padded_reason),
    Rule("VAGUE_WORDING", WARN, "Vague wording leaves the action or time open.",
         _vague_wording),
    Rule("NO_TASKS", WARN, "Outstanding work may have been left out.", _no_tasks),
    Rule("TASK_AFTER_DEADLINE", WARN, "The task falls after the planned review.",
         _task_after_deadline),
    Rule("PRN_NO_INDICATION", WARN, "An as-needed drug needs to say what for.",
         _prn_no_indication),
    Rule("UNSTRUCTURED_MEDICATION_NOTE", WARN,
         "Free-text medication changes are not checked.", _medication_notes),
    Rule("UNSTRUCTURED_TEST_NOTE", WARN,
         "A test only in free text has no owner or due date.", _pending_test_notes),
)


def evaluate(view: HandoffView, now: datetime) -> List[Finding]:
    """Findings for view at time now: BLOCK first, then by field and code."""
    ctx = _parse(view, now)
    found = {}
    for rule in RULES:
        for field, message, fix in rule.check(ctx):
            found.setdefault(
                (rule.code, field), Finding(rule.code, rule.level, field, message, fix))
    return sorted(found.values(), key=lambda f: (f.level != BLOCK, f.field, f.code))

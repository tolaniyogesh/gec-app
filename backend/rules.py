"""OWNER: Member 2. High-precision, context-aware grammar rules (the rule half of the hybrid engine).

Each rule receives a spaCy Doc and yields RuleEdit(start, end, replacement, category, explanation)
with token indices. Rules use the dependency parse, not bare word matching, so that e.g.
  "I have seen him yesterday."                  -> "I saw him yesterday."   (yesterday modifies 'seen')
  "I have read the book you gave me yesterday." -> unchanged                (yesterday modifies 'gave')
"""
import datetime
import re
from typing import NamedTuple

from categories import ARTICLE, PREP, SVA, TENSE


class RuleEdit(NamedTuple):
    start: int
    end: int
    replacement: str
    category: str
    explanation: str


# Past participle -> simple past, only where the two forms differ (otherwise the form is reused).
_PARTICIPLE_TO_PAST = {
    "arisen": "arose", "beaten": "beat", "become": "became", "begun": "began", "bitten": "bit",
    "blown": "blew", "broken": "broke", "chosen": "chose", "come": "came", "done": "did",
    "drawn": "drew", "driven": "drove", "drunk": "drank", "eaten": "ate", "fallen": "fell",
    "flown": "flew", "forgiven": "forgave", "forgotten": "forgot", "frozen": "froze",
    "given": "gave", "gone": "went", "gotten": "got", "grown": "grew", "hidden": "hid",
    "known": "knew", "ridden": "rode", "risen": "rose", "run": "ran", "rung": "rang",
    "seen": "saw", "shaken": "shook", "shown": "showed", "spoken": "spoke", "stolen": "stole",
    "sung": "sang", "sunk": "sank", "swum": "swam", "taken": "took", "thrown": "threw",
    "torn": "tore", "woken": "woke", "worn": "wore", "written": "wrote",
}

# Words whose first sound does not match their first letter.
_CONSONANT_SOUND = re.compile(r"^(uni([^nmd]|$)|ubi|use|usu|usa|uti|ura|ufo|euro|eu[lp]|ewe|one\b|once)", re.I)
_VOWEL_SOUND = re.compile(r"^(hour|honest|honou?r|heir)", re.I)

# (head lemma, wrong prepositions, right preposition; "" = no preposition needed)
_COLLOCATIONS = {
    "interested": ({"on", "at", "about", "for"}, "in"),
    "discuss": ({"about"}, ""),
    "depend": ({"of", "from", "in"}, "on"),
    "afraid": ({"from"}, "of"),
    "married": ({"with"}, "to"),
    "capable": ({"to", "for"}, "of"),
    "consist": ({"from"}, "of"),
    "responsible": ({"of"}, "for"),
}


def _time_kind(tok):
    """'finished' if this token is the head of a finished-past time expression."""
    low = tok.lower_
    if low == "yesterday" or low == "ago":
        return True
    if tok.lemma_.lower() in {"night", "week", "month", "year", "summer", "winter", "spring", "autumn",
                              "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}:
        return any(c.lower_ == "last" for c in tok.lefts) and not any(c.lower_ == "the" for c in tok.lefts)
    return False


def _finished_time(verb):
    """Return the finished-past time expression that modifies `verb` itself, if any."""
    for c in verb.children:
        if c.dep_ in {"npadvmod", "advmod"} and _time_kind(c):
            return c.text if c.lower_ in {"yesterday", "ago"} else f"last {c.text}"
        if c.dep_ == "prep" and c.lower_ == "in":
            for y in c.children:
                if re.fullmatch(r"(1[0-9]|20)\d\d", y.text) and int(y.text) < datetime.date.today().year:
                    return f"in {y.text}"
    return None


def _subject(verb):
    return next((c for c in verb.children if c.dep_ in {"nsubj", "nsubjpass"}), None)


def _is_plural(subj):
    if any(c.dep_ == "conj" for c in subj.children) and any(c.lower_ == "and" for c in subj.children):
        return True
    return subj.lower_ in {"we", "you", "they", "these", "those"} or subj.tag_ in {"NNS", "NNPS"}


def perfect_with_finished_time(doc):
    """CONTEXT-DEPENDENT: present perfect + finished past time -> simple past."""
    for v in doc:
        if v.tag_ not in {"VBN", "VBD"}:
            continue
        aux = [c for c in v.children if c.dep_ in {"aux", "auxpass"}]
        # exactly one auxiliary (have/has) directly before the participle: not a question, negation or passive
        if len(aux) != 1 or aux[0].lower_ not in {"have", "has"} or aux[0].i != v.i - 1:
            continue
        subj, when = _subject(v), _finished_time(v)
        if subj is None or subj.i > aux[0].i or when is None:
            continue
        past = _PARTICIPLE_TO_PAST.get(v.lower_, v.lower_)
        if v.lower_ == "been":
            past = "were" if _is_plural(subj) else "was"
        # "have visited" -> "visited" only drops the auxiliary; "have seen" -> "saw" replaces both words
        end, new = (aux[0].i + 1, "") if past == v.lower_ else (v.i + 1, past)
        yield RuleEdit(aux[0].i, end, new, TENSE,
                       f"'{when}' refers to a finished time, so use the simple past '{past}' "
                       f"instead of the present perfect '{aux[0].text} {v.text}'.")


def progressive_with_since(doc):
    """CONTEXT-DEPENDENT: 'is living ... since 2019' -> 'has been living ... since 2019'."""
    for v in doc:
        if v.tag_ != "VBG":
            continue
        aux = [c for c in v.children if c.dep_ == "aux"]
        if len(aux) != 1 or aux[0].lower_ not in {"am", "is", "are"} or aux[0].i != v.i - 1:
            continue
        since = [c for c in v.children if c.dep_ == "prep" and c.lower_ == "since"
                 and any(g.dep_ == "pobj" for g in c.children)]
        if since:
            new = "has been" if aux[0].lower_ == "is" else "have been"
            yield RuleEdit(aux[0].i, aux[0].i + 1, new, TENSE,
                           "'since' marks an action that started in the past and continues now, "
                           f"so use the present perfect continuous '{new} {v.text}'.")


def article_sound(doc):
    for t in doc[:-1]:
        nxt = doc[t.i + 1]
        if t.lower_ not in {"a", "an"} or t.tag_ != "DT" or not nxt.is_alpha:
            continue
        if nxt.is_upper or len(nxt) == 1:  # acronyms / letters: pronunciation unknown
            continue
        vowel = (nxt.lower_[0] in "aeiou" and not _CONSONANT_SOUND.match(nxt.text)) or bool(_VOWEL_SOUND.match(nxt.text))
        right = "an" if vowel else "a"
        if t.lower_ != right:
            fixed = right.capitalize() if t.text[0].isupper() else right
            yield RuleEdit(t.i, t.i + 1, fixed, ARTICLE,
                           f"Use '{right}' because '{nxt.text}' starts with a {'vowel' if vowel else 'consonant'} sound.")


def agreement(doc):
    """he/she/it have, they/we/you was/is, each/every + noun + have/are/were."""
    for v in doc:
        low = v.lower_
        if low not in {"have", "was", "is", "are", "were", "do"} or v.i == 0:
            continue
        governor = v.head if v.dep_ in {"aux", "auxpass"} else v
        subj = _subject(governor)
        if subj is None or subj.i != v.i - 1:
            continue
        # a modal or inverted auxiliary before the subject ("Does she have", "If she were") blocks the rule
        others = [c for c in governor.children if c.dep_ in {"aux", "auxpass", "mark"} and c.i < v.i]
        if others or (governor.dep_ in {"ccomp", "conj"} and low in {"have", "were"}):
            continue
        each = any(c.lower_ in {"each", "every"} and c.i == subj.left_edge.i for c in subj.children)
        singular = subj.lower_ in {"he", "she", "it"} or (each and subj.tag_ == "NN" and not _is_plural(subj))
        if singular and low in {"have", "are", "do"}:
            new = {"have": "has", "are": "is", "do": "does"}[low]
        elif singular and each and low == "were":
            new = "was"
        elif subj.lower_ in {"we", "you", "they"} and low in {"was", "is"}:
            new = {"was": "were", "is": "are"}[low]
        else:
            continue
        name = f"Each/every {subj.text}" if each else f"'{subj.text}'"
        yield RuleEdit(v.i, v.i + 1, new, SVA,
                       f"{name} takes a {'singular' if singular else 'plural'} verb: use '{new}', not '{v.text}'.")


def collocations(doc):
    for t in doc[:-1]:
        key = t.lemma_.lower() if t.lemma_.lower() in _COLLOCATIONS else t.lower_
        nxt = doc[t.i + 1]
        if key not in _COLLOCATIONS or nxt.lower_ not in _COLLOCATIONS[key][0] or nxt.dep_ != "prep":
            continue
        if not any(c.dep_ in {"pobj", "pcomp"} for c in nxt.children):
            continue
        right = _COLLOCATIONS[key][1]
        why = (f"'{t.text}' is followed by '{right}', not '{nxt.text}'." if right
               else f"'{t.text}' takes a direct object, so '{nxt.text}' is not needed.")
        yield RuleEdit(nxt.i, nxt.i + 1, right, PREP, why)


RULES = [perfect_with_finished_time, progressive_with_since, article_sound, agreement, collocations]


def find_edits(doc):
    """All non-overlapping rule edits, left to right."""
    edits, end = [], 0
    for e in sorted(e for rule in RULES for e in rule(doc)):
        if e.start >= end:
            edits.append(e)
            end = e.end
    return edits

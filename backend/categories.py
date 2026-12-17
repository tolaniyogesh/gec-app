"""OWNER: Member 1 (shared helper for Member 2 & 4).

Single source of truth for our 7 error categories and the mapping from ERRANT edit
types (e.g. 'R:VERB:SVA') to those categories. Use it to label detected edits and to
break evaluation results down per category.
"""

SVA = "Subject-verb agreement"
TENSE = "Verb tense"
ARTICLE = "Article/determiner error"
PREP = "Preposition error"
PRONOUN = "Pronoun agreement"
ORDER = "Word order"
NUMBER = "Singular/plural noun"
OTHER = "Other"

CATEGORIES = [SVA, TENSE, ARTICLE, PREP, PRONOUN, ORDER, NUMBER]

EXPLANATIONS = {
    SVA: "The verb must agree in number and person with its subject.",
    TENSE: "The verb tense does not fit the time reference or context of the sentence.",
    ARTICLE: "An article or determiner is missing, unnecessary, or wrong.",
    PREP: "The preposition is incorrect or unnecessary for this word or phrase.",
    PRONOUN: "The pronoun is wrong or does not agree with what it refers to.",
    ORDER: "The words are not in the standard English order.",
    NUMBER: "The noun should be singular or plural here.",
}


def errant_to_category(errant_type: str) -> str:
    """Map an ERRANT edit type to one of our error categories.

    ERRANT types look like "R:VERB:SVA": an operation (R = replace, M = missing,
    U = unnecessary) followed by the kind of word. Only the ending is compared, so
    "M:DET", "U:DET" and "R:DET" all map to the article category.

    Args:
        errant_type: ERRANT label, in upper or lower case.

    Returns:
        One of CATEGORIES, or OTHER if the type is outside our scope
        (for example spelling or punctuation).
    """
    t = errant_type.upper()
    if t.endswith(":SVA"):
        return SVA
    if t.endswith((":TENSE", ":VERB:FORM", ":VERB:INFL")):  # tense and aspect, e.g. will met -> will meet
        return TENSE
    if t.endswith(":DET"):
        return ARTICLE
    if t.endswith(":PREP"):
        return PREP
    if t.endswith(":PRON"):
        return PRONOUN
    if t.endswith(":WO"):
        return ORDER
    if t.endswith((":NOUN:NUM", ":NOUN:INFL")):  # INFL: childs -> children
        return NUMBER
    return OTHER

"""Turns what she said (Telugu, Hindi or English text) into facts: keywords first, then meaning.

1. Keyword lists + fuzzy matching (facts.yaml): exact, predictable, well under 1 ms. The longest matching phrase wins.
2. Semantic layer (semantic.py): for facts the keywords missed, a small open model compares the meaning of what she
   said with the example sentences in knowledge.yaml (about 10-40 ms). It only accepts clear matches.
A local LLM was tested and rejected: 7-14 s per answer and only 1-4 of 10 facts right. Short phrases (like "ఉంది", "है") only count as an answer to the
question that was just asked, so they cannot set unrelated facts by accident.
"""
import unicodedata

from rapidfuzz import fuzz

from . import content, numbers, semantic

CHOICE_MIN_CHARS = 4  # choice words ("విధవా", "सदरम") count anywhere in what she says
FUZZY_MIN_CHARS = 8   # phrases at least this long may match with small spelling differences
FUZZY_SCORE = 88
EXACT_BONUS = 1000    # an exact phrase always beats a near-match


# Facts that cannot apply to a pension type: never set them from a passing mention (only when asked directly).
NOT_FOR = {"widow": ("sadarem_ok",), "disability": ("death_certificate",), "old_age": ("death_certificate", "sadarem_ok")}

ORDERED_BONUS = 500   # all words of the phrase present, in order, with other words between ("భర్త రెండేళ్ళ క్రితం చనిపోయారు")
ORDERED_SPAN = 40     # ...but not too far apart


def _is_vowel_sign(c: str) -> bool:
    o = ord(c)
    return 0x0C3E <= o <= 0x0C4C or 0x093E <= o <= 0x094C  # Telugu, Devanagari dependent vowel signs


def normalize(text: str) -> str:
    text = text.replace("‌", "").replace("‍", "").lower()
    text = "".join(" " if unicodedata.category(c).startswith("P") else c for c in text)
    # Speech recognition sometimes doubles a vowel sign ("లేదుూ", "అత్తగారికిీ"): keep the first one.
    out = []
    for c in text:
        if out and _is_vowel_sign(c) and _is_vowel_sign(out[-1]):
            continue
        out.append(c)
    text = " ".join("".join(out).split())
    for wrong, right in content.lines().get("heard_as", {}).items():  # common mis-hearings, e.g. పెంచం -> పెన్షన్
        text = text.replace(wrong, right)
    return text


def _contains(text: str, phrase: str) -> bool:
    """Telugu / Hindi phrases match inside longer words (they join onto words: "పెన్షన్‌కి"). English phrases must
    match whole words, or "no" would be found inside "know" and "not"."""
    if phrase.isascii():
        return f" {phrase} " in f" {text} "
    return phrase in text


def _find(text: str, word: str, start: int = 0) -> int:
    if not word.isascii():
        return text.find(word, start)
    padded = f" {text} "
    pos = padded.find(f" {word} ", start)
    return pos  # index in padded text = index of the word in text, since the leading space shifts by one


def _in_order(text: str, words: list[str]) -> bool:
    pos = start = _find(text, words[0])
    if pos < 0:
        return False
    for w in words[1:]:
        pos = _find(text, w, pos + 1)
        if pos < 0:
            return False
    return pos - start <= ORDERED_SPAN + sum(map(len, words))


def phrase_score(text: str, phrase: str, fuzzy: bool = True, ordered: bool = True) -> float:
    """Score of the phrase in the text: exact matches beat near-matches, longer beats shorter; 0 if absent."""
    p = normalize(phrase)
    if not p:
        return 0.0
    if _contains(text, p):
        return EXACT_BONUS + len(p)
    words = p.split()
    if fuzzy and ordered and len(words) >= 2 and _in_order(text, words):
        return ORDERED_BONUS + len(p)
    if fuzzy and len(p) >= FUZZY_MIN_CHARS and len(text) >= len(p) - 1 and fuzz.partial_ratio(p, text) >= FUZZY_SCORE:
        return float(len(p))
    return 0.0


def best_match(text: str, phrases: list[str], min_chars: int = 0, fuzzy: bool = True, ordered: bool = True) -> float:
    return max((phrase_score(text, p, fuzzy, ordered) for p in phrases if len(normalize(p)) >= min_chars), default=0.0)


def _leading_answer(norm: str, lang: str) -> str | None:
    """People answer yes/no first: "లేదు, ఆవిడ ..." / "नहीं, वह ...". The first word decides."""
    first = norm.split()[0]
    words = content.lines()
    if first in {normalize(w) for w in words["no_words"][lang] if " " not in w}:
        return "no"
    if first in {normalize(w) for w in words["yes_words"][lang] if " " not in w}:
        return "yes"
    return None


def is_filler(text: str, lang: str) -> bool:
    """True if she only hummed or made thinking sounds ("హ్మ్", "ఆ", "हम्म"), or nothing readable was heard."""
    norm = normalize(text)
    letters = [c for c in norm if not c.isspace()]
    if len(letters) <= 1:
        return True
    fillers = {normalize(f) for f in content.lines()["fillers"][lang]}
    return all(word in fillers or len(set(word)) == 1 for word in norm.split())  # also "ఆఆఆ", "aaa"


def switch_language(text: str, lang: str) -> str | None:
    """ "Speak in English" -> "en" (only another language than the one she is using)."""
    norm = normalize(text)
    for target, said in content.lines()["switch_lang"].items():
        if target != lang and norm and best_match(norm, said[lang], fuzzy=False) > 0:
            return target
    return None


def is_backchannel(text: str, lang: str) -> bool:
    """Only "okay" / "హా" / "अच्छा" / humming: listening along, not an answer."""
    norm = normalize(text)
    return is_filler(text, lang) or norm in {normalize(w) for w in content.lines()["backchannel"][lang]}


def detect_command(text: str, lang: str) -> str | None:
    norm = normalize(text)
    if not norm:
        return None
    # Thanks / "I'll handle it" / "don't talk" count anywhere, even inside a long sentence (exact words only).
    if best_match(norm, content.lines()["end_phrases"][lang], fuzzy=False) > 0:
        return "end"
    if best_match(norm, content.lines()["thanks_phrases"][lang], fuzzy=False) > 0:
        return "thanks"  # the conversation decides: goodbye after the answer, "you're welcome" before it
    if norm in {normalize(w) for w in content.lines()["what_words"][lang]}:
        return "repeat"  # only "what?" / "ఏమిటి?": say the last thing again
    if len(norm.split()) > 4:  # other commands are short; long answers are not commands
        return None
    for command, phrases in content.lines()["commands"].items():
        if best_match(norm, phrases[lang]) > 0:
            return command
    return None


def other_scheme(text: str, lang: str, any_pension: bool = False) -> bool:
    """True if she talks about a different scheme (ration card, housing, Amma Vodi...) and not about a pension
    (any_pension: even if she also said "pension")."""
    norm = normalize(text)
    words = content.lines()
    if not norm or (not any_pension and best_match(norm, words["pension_words"], fuzzy=False) > 0):
        return False
    return best_match(norm, words["other_schemes"][lang], fuzzy=False) > 0


def has_pension_word(text: str) -> bool:
    return best_match(normalize(text), content.lines()["pension_words"], fuzzy=False) > 0


def pension_problem(text: str) -> bool:
    """ "...pension is not coming / stopped": a pension word and a not-coming word."""
    return has_pension_word(text) and best_match(normalize(text), content.lines()["no_problem_unless"], fuzzy=False) > 0


def pension_fine(text: str) -> bool:
    """ "My pension IS coming (but I have no ration card)": a pension word, a coming word, no not-coming word."""
    norm = normalize(text)
    words = content.lines()
    return (has_pension_word(text) and best_match(norm, words["received_words"], fuzzy=False) > 0
            and best_match(norm, words["pension_not_coming"], fuzzy=False) == 0)


def small_talk(text: str, lang: str) -> str | None:
    """Everyday questions to the app ("what is your name?", "how are you?", "are you a person?"), recognised by
    exact word pieces in lines.yaml small_talk. Returns the key of its answer in social, or None."""
    norm = normalize(text)
    words = content.lines()
    if not norm:
        return None
    for key, phrases in words["small_talk"].items():
        if key == "my_name" and best_match(norm, words["not_our_name"], fuzzy=False) > 0:
            continue  # "the pension is in your name", not "what is your name?"
        if key in words["small_talk_alone"] and has_pension_word(text):
            continue  # "hello, my pension stopped": a problem, not a greeting
        if key == "no_problem" and best_match(norm, words["no_problem_unless"], fuzzy=False) > 0:
            continue  # "no such problems, BUT my pension is not coming": that is a problem
        if best_match(norm, phrases[lang], fuzzy=False) > 0:
            return key
    return None


def extract(text: str, lang: str, asked: str | None = None) -> dict[str, str]:
    """Return {fact: value} for everything recognisable in the text."""
    norm = normalize(text)
    found: dict[str, str] = {}
    if not norm:
        return found
    off_topic = False  # her yes / no was about a different point than the one we asked
    for name, fact in content.facts().items():
        if name == asked:
            min_chars, fuzzy = 0, True
        elif fact["kind"] == "choice":
            min_chars, fuzzy = CHOICE_MIN_CHARS, True
        else:  # a yes/no fact she was not asked about: only a long, exact phrase counts
            min_chars, fuzzy = 9, False
        if name == asked and fact["kind"] == "yesno" and (lead := _leading_answer(norm, lang)):
            if not _about_something_else(norm, asked, lang):
                # "No, sorry, she DOES live with us": the "no" corrects us; the rest of the sentence is the answer.
                rest = " ".join(norm.split()[1:])
                fixed = (extract(rest, lang).get(asked)
                         if lead == "no" and len(rest.split()) >= 2 and not semantic._has_negation(rest) else None)
                found[name] = "yes" if fixed == "yes" else lead
                continue
            # "అవును, మా అత్తగారికి వస్తుంది" to "does she live with you?": the yes answers a different point.
            # Don't guess; the conversation asks again.
            off_topic = True
        ordered = fact["kind"] == "choice"  # loose word order only for choices, never for yes/no
        only_asked = set() if name == asked else set(fact.get("asked_only", {}).get(lang, []))
        scores = {value: best_match(norm, [w for w in words.get(lang, []) if w not in only_asked], min_chars, fuzzy, ordered)
                  for value, words in fact["values"].items()}
        value, score = max(scores.items(), key=lambda kv: kv[1])
        if score > 0 and value == "yes" and fact["kind"] == "yesno" and name != asked and lang != "te" \
                and _negated_before(norm, fact["values"]["yes"].get(lang, [])):
            continue  # "I do NOT have the death certificate" contains "have the death certificate"
        if score > 0:
            found[name] = value
    found.update(numbers.age_facts(norm, lang, asked, found))
    found.update(semantic.find(norm, skip=set(found)))
    for name in NOT_FOR.get(found.get("pension_type"), ()):
        if name != asked:
            found.pop(name, None)  # e.g. a widow's "certificate" is the death certificate, never SADAREM
    if asked and asked not in found and not off_topic and not (semantic.mentions(norm) - set(found) - {asked}):
        # (Not when the sentence is about another topic: "maybe my Aadhaar is NOT linked" to "does anyone else get a
        # pension?" is no answer to it. We ask again.)
        answer = _generic_answer(norm, lang)
        fact = content.facts()[asked]
        if answer == "unknown":
            found[asked] = fact.get("unknown_means", "unknown")
        elif answer and fact["kind"] == "yesno":
            found[asked] = answer
        elif answer and fact.get(f"{answer}_means"):
            found[asked] = fact[f"{answer}_means"]
    if found.get("other_pensioner") == "yes" and best_match(norm, content.lines()["no_problem_unless"], fuzzy=False) > 0 \
            and best_match(norm, content.lines()["received_words"], fuzzy=False) == 0:
        del found["other_pensioner"]  # "my mother's pension is NOT coming": not "someone else already gets one"
    return found


def said_unknown(text: str, lang: str) -> bool:
    """She said she doesn't know ("తెలియదు", "पता नहीं", "not sure")."""
    return best_match(normalize(text), content.lines()["unknown_words"][lang]) > 0


def _negated_before(norm: str, phrases: list[str]) -> bool:
    """Is a matched "yes" phrase directly preceded (within 3 words) by not / नहीं? (English and Hindi only: Telugu
    puts the negation after the verb, and its short negation words also occur inside other words.)"""
    padded = f" {norm} "
    for phrase in phrases:
        p = normalize(phrase)
        pos = padded.find(f" {p} ") if p else -1
        if pos < 0:
            continue
        before = " ".join(padded[:pos].split()[-3:])
        if before and semantic._has_negation(before):
            return True
    return False


def _about_something_else(norm: str, asked: str, lang: str) -> bool:
    """After a leading yes/no, does the rest of the sentence clearly talk about a different fact?"""
    rest = " ".join(norm.split()[1:])
    if len(rest.split()) < 2:
        return False
    said = extract(rest, lang)
    return asked not in said and any(name != asked for name in said)


def _generic_answer(norm: str, lang: str) -> str | None:
    words = content.lines()
    unknown = best_match(norm, words["unknown_words"][lang])
    no = best_match(norm, words["no_words"][lang])
    yes = best_match(norm, words["yes_words"][lang])
    if unknown and unknown >= no:
        return "unknown"
    if no:  # a negation anywhere ("రావడం లేదు", "नहीं है") outweighs a yes-word
        return "no"
    if yes:
        return "yes"
    return None

def find_name(text: str, lang: str) -> str | None:
    """'నా పేరు హేమంత్' / 'मेरा नाम हेमंत है' / 'my name is Hemanth' -> the name. Only after a clear marker."""
    words = content.lines()
    norm = normalize(text)
    for marker in sorted(words["name_markers"][lang], key=len, reverse=True):
        m = normalize(marker)
        pos = f" {norm} ".find(f" {m} ")
        if pos < 0:
            continue
        rest = [w for w in norm[pos + len(m):].split() if normalize(w) not in {normalize(t) for t in words["name_trailers"]}]
        if not rest:
            return None
        name = rest[0]
        not_names = {normalize(w) for k in ("yes_words", "no_words", "unknown_words") for w in words[k][lang]}
        if len(name) < 2 or name in not_names:
            return None
        return name.capitalize() if name.isascii() else name
    return None


def is_question(text: str, lang: str) -> bool:
    """She asked something ("ఎంత వస్తుంది?", "कब आएगी?", "how much is it?")."""
    return "?" in text or best_match(normalize(text), content.lines()["question_words"][lang], fuzzy=False) > 0


def social_intent(text: str) -> str | None:
    return semantic.intent(normalize(text))

"""Letter details by voice: name, village, Aadhaar last 4 digits and phone.

Speech recognition gets names and numbers wrong more often than ordinary answers, so nothing here is trusted
silently: the page always shows the value, reads it back and lets her confirm, re-record or type it.
Values are never stored on the server or written to the log.
"""
import re
import unicodedata

from . import content, understand

FIELDS = ("name", "village", "aadhaar4", "phone")
DIGIT_FIELDS = {"aadhaar4": 4, "phone": 10}

# Number words as speech recognition writes them (native script), plus English digits said aloud.
DIGIT_WORDS = {
    "te": {
        "సున్నా": "0", "సున్న": "0", "జీరో": "0", "ఒకటి": "1", "ఒక్కటి": "1", "వన్": "1", "రెండు": "2", "టూ": "2",
        "మూడు": "3", "త్రీ": "3", "నాలుగు": "4", "ఫోర్": "4", "ఐదు": "5", "అయిదు": "5", "ఫైవ్": "5", "ఆరు": "6",
        "సిక్స్": "6", "ఏడు": "7", "సెవెన్": "7", "ఎనిమిది": "8", "ఎయిట్": "8", "తొమ్మిది": "9", "నైన్": "9",
    },
    "hi": {
        "शून्य": "0", "जीरो": "0", "ज़ीरो": "0", "एक": "1", "वन": "1", "दो": "2", "टू": "2", "तीन": "3", "थ्री": "3",
        "चार": "4", "फोर": "4", "पांच": "5", "पाँच": "5", "पाच": "5", "फाइव": "5", "छह": "6", "छः": "6", "छे": "6", "छ": "6",
        "सिक्स": "6", "सात": "7", "सेवन": "7", "आठ": "8", "एट": "8", "नौ": "9", "नाइन": "9",
    },
    # English: whole words only (see _english_digits); Whisper often writes digits directly ("98480 12345").
    "en": {
        "zero": "0", "oh": "0", "one": "1", "two": "2", "three": "3", "four": "4",
        "five": "5", "six": "6", "seven": "7", "eight": "8", "nine": "9",
    },
}
NATIVE_DIGITS = {**{chr(0x0C66 + i): str(i) for i in range(10)}, **{chr(0x0966 + i): str(i) for i in range(10)}}


def _english_digits(text: str) -> str:
    """'nine eight 4 7' / 'double five' / '98480-12345' -> digits. Other words are ignored."""
    words, out, repeat = DIGIT_WORDS["en"], [], 1
    for token in understand.normalize(text).split():
        if token in ("double", "triple"):
            repeat = 2 if token == "double" else 3
            continue
        digits = token if token.isdigit() else words.get(token, "")
        if digits:
            out.append(digits[0] * repeat + digits[1:])
        repeat = 1
    return "".join(out)


def spoken_digits(text: str, lang: str) -> str:
    """'తొమ్మిది ఎనిమిది 4 ఏడు' -> '9847'. Words may also run together ('రెండుమూడు')."""
    if lang == "en":
        return _english_digits(text)
    words = sorted(DIGIT_WORDS[lang].items(), key=lambda kv: -len(kv[0]))
    out = []
    for token in understand.normalize(text).split():
        token = "".join(NATIVE_DIGITS.get(c, c) for c in token)
        found, i = [], 0
        while i < len(token):
            if token[i].isdigit():
                found.append(token[i])
                i += 1
                continue
            for word, digit in words:
                if token.startswith(word, i):
                    found.append(digit)
                    i += len(word)
                    break
            else:
                found = []  # an ordinary word ("నంబర్", "दोबारा"): it is not a number, ignore all of it
                break
        out += found
    return "".join(out)


def _tokens(text: str) -> list[str]:
    """Words of what she said, without punctuation or broken pieces the recogniser sometimes leaves, like 'ూరు'
    (a vowel sign with its letter cut off)."""
    text = re.sub(r"[.,!?;:।|\"“”()]", " ", text.replace("’", "'"))
    return [_clean(w) for w in text.split() if not unicodedata.category(w[0]).startswith("M")]


def _hum(word: str, lang: str) -> bool:
    """'umm', 'హ్మ్', 'aaa'. A one-letter word is NOT a hum by itself: 'I am ...', the initial in 'K. Lakshmi'."""
    fillers = {understand.normalize(f) for f in content.lines()["fillers"][lang]}
    w = understand.normalize(word)
    return w in fillers or (len(w) > 2 and len(set(w)) == 1)


def _key(word: str) -> str:
    """For comparing words: the recogniser writes गांव / गाँव / गाव and ज़िला / जिला interchangeably."""
    return "".join(c for c in word.lower() if c not in "ँं़")


def _vowel_sign(c: str) -> bool:
    return "ా" <= c <= "ౌ" or "ा" <= c <= "ौ"  # Telugu / Devanagari vowel signs (not the virama)


def _clean(word: str) -> str:
    """'కావలిి' -> 'కావలి', 'లక్ష్మిీ' -> 'లక్ష్మి': the recogniser sometimes writes two vowel signs in a row, which
    no word has. The first one is kept."""
    out = []
    for c in word:
        if out and _vowel_sign(c) and _vowel_sign(out[-1]):
            continue
        out.append(c)
    return "".join(out)


def _phrases(items) -> list[tuple[str, ...]]:
    return sorted({tuple(_key(w) for w in str(p).split()) for p in items}, key=len, reverse=True)


def _strip_phrases(text: str, field: str, lang: str) -> str:
    """'My village name is Nellore' / 'నేను నెల్లూరులో ఉంటాను' / 'मैं नेल्लोर से हूँ' -> the value alone.
    Lead-in and closing words are removed again and again, but the last word is always kept."""
    cfg = content.lines()["field_strip"]
    lead = _phrases(cfg["lead"].get(field, {}).get(lang, []) + cfg["lead"]["any"][lang])
    tail = _phrases(cfg["tail"].get(field, {}).get(lang, []) + cfg["tail"]["any"][lang])
    locative = {w.lower() for w in cfg["locative"].get(lang, [])} if field == "village" else set()
    words = _tokens(text)
    low = lambda ws: tuple(_key(w) for w in ws)
    changed = True
    while changed and len(words) > 1:
        changed = False
        for p in lead:  # before the hum check: "I am ..." starts with a one-letter word that is not a hum
            if len(words) > len(p) and low(words[:len(p)]) == p:
                words, changed = words[len(p):], True
                break
        if changed:
            continue
        for p in tail:
            if len(words) > len(p) and low(words[-len(p):]) == p:
                words, changed = words[:-len(p)], True
                if p[-1] in locative and words[-1].endswith("లో") and len(words[-1]) > 3:
                    words[-1] = words[-1][:-2]  # "నెల్లూరులో ఉంటాను" -> "నెల్లూరు"
                break
        if changed:
            continue
        if _hum(words[0], lang):
            words, changed = words[1:], True
        elif _hum(words[-1], lang):
            words, changed = words[:-1], True
    value = " ".join(words).strip()
    if lang == "en" and value.islower():
        value = value.title()  # "nellore" -> "Nellore"
    return value


def read_field(field: str, text: str, lang: str) -> dict:
    """Returns {"value": what goes in the box, "ok": whether it looks complete, "skip": she asked to skip}."""
    if understand.best_match(understand.normalize(text), content.lines()["skip_words"][lang], fuzzy=False) > 0:
        return {"value": "", "ok": False, "skip": True}
    if field in DIGIT_FIELDS:
        digits = spoken_digits(text, lang)
        if field == "aadhaar4":
            digits = digits[-4:]  # only the last 4 digits are ever kept, even if she says the whole number
            return {"value": digits, "ok": len(digits) == 4, "skip": False}
        if len(digits) == 12 and digits.startswith("91"):
            digits = digits[2:]  # "+91 98480 12345"
        elif len(digits) == 11 and digits.startswith("0"):
            digits = digits[1:]  # "0 98480 12345"
        # An Indian mobile number has 10 digits and starts with 6-9; anything else is shown with "check the digits".
        return {"value": digits, "ok": len(digits) == 10 and digits[0] in "6789", "skip": False}
    if understand.is_filler(text, lang):
        return {"value": "", "ok": False, "skip": False}
    value = _strip_phrases(text, field, lang)
    return {"value": value, "ok": bool(value), "skip": False}


def correction(field: str, text: str, lang: str) -> dict:
    """Her answer to 'Is this right?' may carry the right value: 'No, it's Kavali' / 'కాదు, కావలి' / just 'Kavali'.
    Returns read_field's result, or an empty value when there is no new value in it ('No, that's wrong', 'what?')."""
    none = {"value": "", "ok": False, "skip": False}
    l = content.lines()
    lead = _phrases(l["confirm_lead"][lang] + l["yes_words"][lang] + l["no_words"][lang])
    words = _tokens(text)
    if words and understand.normalize(words[0]) in {understand.normalize(w) for w in l["strong_yes"][lang]}:
        return none  # "Yes, go ahead" is a yes, not the village "Go Ahead"
    changed = True
    while changed and words:
        changed = False
        if _hum(words[0], lang):
            words, changed = words[1:], True
            continue
        for p in lead:
            if len(words) >= len(p) and tuple(_key(w) for w in words[:len(p)]) == p:
                words, changed = words[len(p):], True
                break
    if lang == "en" and "not" in (low := [w.lower() for w in words]) and low.index("not") > 0:
        words = words[:low.index("not")]  # "Kavali, not Nellore" -> "Kavali"
    if not words:
        return none
    out = read_field(field, " ".join(words), lang)
    if out["skip"] or not out["value"]:
        return none
    if field in DIGIT_FIELDS:
        return out if len(out["value"]) >= 3 else none  # "हाँ एक दम सही" is not the number 1
    junk = {_key(str(w)) for w in l["not_a_value"][lang]}
    if all(_key(w) in junk for w in _tokens(out["value"])):
        return none
    return out


def is_echo(text: str, field: str, lang: str) -> bool:
    """True when what was 'heard' is the app's own question or read-back, picked up by the microphone (laptop
    speakers): most of its words are words of those lines. Her real answers share at most a word or two with them."""
    # Judge only what is left after her lead-in words: "My village name is Nellore" shares "village" and "name"
    # with the question, but what is left ("Nellore") is hers.
    words = [_key(w) for w in _tokens(_strip_phrases(text, field, lang))]
    if len(words) < 3:
        return False
    l = content.lines()
    own = " ".join([l["field_questions"][field][lang], l["fill_retry"][lang], l["fill_intro"][lang],
                    l["fill_again"][lang], l["field_confirm"][lang], l["field_labels"][field][lang]])
    mine = {_key(w) for w in _tokens(own)}
    answers = {_key(str(w)) for w in l["yes_words"][lang] + l["no_words"][lang] + l["strong_yes"][lang]}
    shared = [w for w in words if w in mine]
    # "No, it is Kavali" shares "no", "it", "is" with the read-back: short words and yes / no words don't count.
    telling = [w for w in shared if len(w) > 2 and w not in answers]
    return len(shared) / len(words) >= 0.6 and len(telling) >= 2


def spoken_value(field: str, value: str, lang: str) -> str:
    """How the value is read back: digits one by one, so '9847' is heard as 'nine eight four seven'."""
    if field in DIGIT_FIELDS:
        names = {}
        for word, digit in DIGIT_WORDS[lang].items():
            names.setdefault(digit, word)  # the first word listed for each digit is the plain native one
        return " ".join(names[d] for d in value)
    return value


def confirm_answer(text: str, lang: str) -> str | None:
    """'yes', 'no' or None for her answer to 'Is this right?'."""
    norm = understand.normalize(text)
    if not norm:
        return None
    heard_as = content.lines()["confirm_heard_as"][lang]  # short yes / no words the recogniser often mis-writes
    first = norm.split()[0]
    if first in heard_as:
        return heard_as[first]
    lead = understand._leading_answer(norm, lang)
    return lead or understand._generic_answer(norm, lang)


def prompts(lang: str) -> dict:
    """The spoken question for each field."""
    q = content.lines()["field_questions"]
    return {f: {"text": q[f][lang], "en": q[f]["en"]} for f in FIELDS}


def confirm_line(field: str, value: str, lang: str) -> dict:
    """'Your phone: nine eight ... Is this right?'"""
    t = content.lines()["field_confirm"]
    label = content.lines()["field_labels"][field]
    return {
        "text": t[lang].replace("{label}", label[lang]).replace("{value}", spoken_value(field, value, lang)),
        "en": t["en"].replace("{label}", label["en"]).replace("{value}", value),
    }


def fixed_lines(lang: str) -> list[str]:
    """Every fixed line of the letter helper, so it is turned into audio at build time."""
    l = content.lines()
    return [l["field_questions"][f][lang] for f in FIELDS] + [l[k][lang] for k in ("fill_intro", "fill_done", "fill_retry", "fill_again", "fill_missing")]

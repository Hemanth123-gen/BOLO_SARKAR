"""Reads numbers in what she said, so an age is understood however it is spoken:
"62", "అరవై రెండు", "बासठ", "sixty two" -> 62.  Old-age pension needs 60 or more.

Only numbers that look like an age are used: 40-110 anywhere in a sentence, or any 18-110 when we just asked her age.
Smaller numbers are usually durations ("రెండేళ్ళుగా", "two years"); a number before "percent" or "rupees" is not an age.
"""
import re

TE_TENS = {"ఇరవై": 20, "ముప్పై": 30, "ముప్ఫై": 30, "నలభై": 40, "నలబై": 40, "యాభై": 50, "యాబై": 50, "అరవై": 60,
           "అరవయ్": 60, "డెబ్బై": 70, "డెబ్భై": 70, "ఎనభై": 80, "ఎనబై": 80, "తొంభై": 90, "తొంబై": 90}
TE_UNITS = {"ఒకటి": 1, "ఒక": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5, "అయిదు": 5, "ఆరు": 6, "ఏడు": 7,
            "ఎనిమిది": 8, "తొమ్మిది": 9}
EN_TENS = {"twenty": 20, "thirty": 30, "forty": 40, "fourty": 40, "fifty": 50, "sixty": 60, "seventy": 70,
           "eighty": 80, "ninety": 90}
EN_UNITS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9}
# Hindi numbers are irregular words, so they are listed (40-99, common spellings; nukta removed before matching).
HI = {
    "चालीस": 40, "इकतालीस": 41, "बयालीस": 42, "तैंतालीस": 43, "चवालीस": 44, "चौवालीस": 44, "पैंतालीस": 45,
    "छियालीस": 46, "सैंतालीस": 47, "अडतालीस": 48, "उनचास": 49, "पचास": 50, "इक्यावन": 51, "बावन": 52,
    "तिरपन": 53, "चौवन": 54, "पचपन": 55, "छप्पन": 56, "सत्तावन": 57, "अट्ठावन": 58, "अठ्ठावन": 58, "अठावन": 58,
    "उनसठ": 59, "साठ": 60, "इकसठ": 61, "बासठ": 62, "तिरसठ": 63, "चौंसठ": 64, "चौसठ": 64, "पैंसठ": 65,
    "छियासठ": 66, "सडसठ": 67, "अडसठ": 68, "उनहत्तर": 69, "सत्तर": 70, "इकहत्तर": 71, "बहत्तर": 72,
    "तिहत्तर": 73, "चौहत्तर": 74, "पचहत्तर": 75, "छिहत्तर": 76, "सतहत्तर": 77, "अठहत्तर": 78, "उन्यासी": 79,
    "उनासी": 79, "अस्सी": 80, "इक्यासी": 81, "बयासी": 82, "तिरासी": 83, "चौरासी": 84, "पचासी": 85,
    "छियासी": 86, "सत्तासी": 87, "अट्ठासी": 88, "नवासी": 89, "नब्बे": 90,
}
NOT_AGE_NEXT = ("శాతం", "పర్సెంట్", "రూపాయ", "వేల", "प्रतिशत", "परसेंट", "रुपय", "रुपए", "हज़ार", "हजार",
                "percent", "rupees", "rs", "thousand")
NATIVE_DIGITS = {**{chr(0x0C66 + i): str(i) for i in range(10)}, **{chr(0x0966 + i): str(i) for i in range(10)}}


def _plain_hindi(word: str) -> str:
    return word.replace("़", "").replace("ड़", "ड").replace("ढ़", "ढ")


def numbers_in(text: str) -> list[tuple[int, str]]:
    """Every number in the text, with the word that follows it: [(62, "ఏళ్ళు"), ...]."""
    words = ["".join(NATIVE_DIGITS.get(c, c) for c in w) for w in text.split()]
    out, i = [], 0
    while i < len(words):
        w, value, used = words[i], None, 1
        nxt = words[i + 1] if i + 1 < len(words) else ""
        digits = re.match(r"^(\d+)", w)
        if digits:
            value = int(digits.group(1))
        elif (tens := next((v for k, v in TE_TENS.items() if w.startswith(k)), None)) is not None:
            unit = next((v for k, v in TE_UNITS.items() if nxt.startswith(k)), None)
            value, used = (tens + unit, 2) if unit else (tens, 1)
        elif w in EN_TENS:
            unit = EN_UNITS.get(nxt)
            value, used = (EN_TENS[w] + unit, 2) if unit else (EN_TENS[w], 1)
        elif _plain_hindi(w) in HI:
            value = HI[_plain_hindi(w)]
        if value is not None:
            out.append((value, words[i + used] if i + used < len(words) else ""))
        i += used
    return out


NOT_AGE_TOPIC = ("percent", "శాతం", "प्रतिशत", "sadarem", "సదరం", "सदरम", "disability", "వైకల్యం", "विकलांगता")


def age_facts(norm: str, lang: str, asked: str | None, found: dict) -> dict[str, str]:
    """{"age_ok": "yes"/"no"} when she said an age; {} otherwise.
    Words win over numbers: "No, I am not sixty yet" was already answered as no, and must stay no."""
    if "age_ok" in found:
        return {}
    if asked != "age_ok" and any(w in norm for w in NOT_AGE_TOPIC):  # "sadarem below forty percent" is not an age
        return {}
    low = 18 if asked == "age_ok" else 40
    for value, after in numbers_in(norm):
        if any(after.startswith(x) for x in NOT_AGE_NEXT):
            continue
        if low <= value <= 110:
            return {"age_ok": "yes" if value >= 60 else "no"}
    return {}

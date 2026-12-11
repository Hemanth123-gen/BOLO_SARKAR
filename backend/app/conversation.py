"""One conversation: remembers the facts, asks only what is missing, and produces the final answer."""
from dataclasses import dataclass, field

from . import content, diagnose, documents, understand

MAX_QUESTIONS = 10


def line(entry: dict, lang: str) -> dict:
    return {"text": entry[lang], "en": entry["en"]}


@dataclass
class Reply:
    lines: list[dict]                  # [{"text": native, "en": English caption}]
    asking: str | None = None          # fact being asked, if any
    result: dict | None = None         # final answer, once diagnosed
    command: str | None = None         # "stop" / "repeat" / "restart" when she gave a command


@dataclass
class Conversation:
    lang: str
    facts: dict = field(default_factory=dict)
    asking: str | None = None
    reprompted: set = field(default_factory=set)
    questions: int = 0
    last_lines: list = field(default_factory=list)
    result: dict | None = None
    guessed: set = field(default_factory=set)  # facts she did not know, or we could not get: answer says "most likely"

    def greet(self) -> Reply:
        return self._say([line(content.lines()["greeting"], self.lang)])

    def hear(self, text: str) -> Reply:
        if understand.is_filler(text, self.lang):  # also covers noise that produced no words at all
            return Reply([], self.asking, self.result, "ignore")  # humming: stay silent, keep listening
        command = understand.detect_command(text, self.lang)
        if command == "end":
            return self._goodbye()
        if command == "repeat":
            return Reply(self.last_lines, self.asking, self.result, command)
        if command == "stop":
            return Reply([], self.asking, self.result, command)
        if command == "restart":
            self.__init__(self.lang)
            return self._say([line(content.lines()["restart"], self.lang)], command=command)
        if not understand.normalize(text):
            return self._say([line(content.lines()["didnt_hear"], self.lang)], keep_asking=True)
        found = understand.extract(text, self.lang, self.asking)
        if self.asking and self.asking in found and understand.said_unknown(text, self.lang):
            self.guessed.add(self.asking)
        if self.result:  # already answered: a new pension problem starts a new case; anything else ends politely
            if not found:
                return self._goodbye()
            self.__init__(self.lang)
            found = understand.extract(text, self.lang)
        for name, value in found.items():
            if name == self.asking or name not in self.facts:
                self.facts[name] = value

        if self.asking and self.asking not in found:
            if self.asking not in self.reprompted:
                self.reprompted.add(self.asking)
                return self._say([line(content.facts()[self.asking]["simple"], self.lang)], keep_asking=True)
            self.facts[self.asking] = "unknown"  # asked twice: move on rather than ask a third time
            self.guessed.add(self.asking)

        return self.next_step()

    def next_step(self) -> Reply:
        action, target = diagnose.decide(self.facts)
        if action == "ask" and self.questions < MAX_QUESTIONS:
            self.asking = target
            self.questions += 1
            return self._say([line(content.facts()[target]["question"], self.lang)], asking=target)
        reason = target if action == "diagnose" else content.rules()["fallback"]
        self.asking = None
        likely = bool(self.guessed & set(reason.get("when", {})))  # the answer rests on something she wasn't sure of
        also = diagnose.also_check(self.facts, reason)
        self.result = documents.build_result(reason, self.facts, self.lang, likely=likely, also=also)
        return self._say(documents.spoken_answer(reason, self.lang, likely=likely), result=self.result)

    def _goodbye(self) -> Reply:
        """She is done. Say one polite line; the page stops listening and keeps the result on screen."""
        self.asking = None
        key = "goodbye_done" if self.result else "goodbye"
        return self._say([line(content.lines()[key], self.lang)], result=self.result, command="end")

    def _say(self, lines: list[dict], asking: str | None = None, result: dict | None = None,
             keep_asking: bool = False, command: str | None = None) -> Reply:
        self.last_lines = lines
        return Reply(lines, self.asking if keep_asking else asking, result, command)

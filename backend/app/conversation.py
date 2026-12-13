"""One conversation: remembers the facts, asks only what is missing, and produces the final answer.

It talks like a helpful person at the counter, not a form:
- says back what it understood ("Okay: your mother-in-law gets the pension and lives with another son"),
- answers what she actually said (her name, "can you hear me?", confusion, "it's for my mother") and then
  gently comes back to its question,
- shows empathy once, varies its "okay"s, and says honestly when it doesn't know something.
Every decision about the pension is still made by the fixed rules (diagnose.py).
"""
import random
from dataclasses import dataclass, field

from . import chat, content, diagnose, documents, understand

MAX_QUESTIONS = 10
MAX_SOCIAL = 5      # side-talk answered per question before we move on (questions don't count)
MAX_ACKS = 2        # facts said back per turn (more would be a long speech)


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
    name: str | None = None
    social: int = 0                            # side-talk answered since the last question
    comforted: bool = False
    silences: int = 0                          # silences in a row while waiting for her (see silence())

    def greet(self) -> Reply:
        return self._say([line(content.lines()["greeting"], self.lang)])

    def silence(self) -> Reply:
        """She said nothing for a while (the page waits 8 s). First time: the question again, in simpler words.
        Second time in a row: tell her to tap the mic when ready, and the page stops listening (command "pause").
        Nothing she told us is lost."""
        lines = content.lines()
        self.silences += 1
        if self.silences >= 2:
            self.silences = 0
            return self._say([line(lines["silence_pause"], self.lang)], keep_asking=True, command="pause")
        if self.asking:
            fact = content.facts()[self.asking]
            return self._say([line(lines["silence_again"], self.lang), line(fact.get("simple") or fact["question"], self.lang)],
                             keep_asking=True)
        return self._say([line(lines["silence_invite"], self.lang)])

    def hear(self, text: str, interrupted: bool = False) -> Reply:
        self.silences = 0
        if interrupted and understand.is_backchannel(text, self.lang):
            # "hmm" / "okay" while the app was still explaining: she is listening along. Carry on where it stopped.
            return Reply([], self.asking, self.result, "resume")
        if understand.is_filler(text, self.lang):  # also covers noise that produced no words at all
            return Reply([], self.asking, self.result, "ignore")  # humming: stay silent, keep listening
        if target := understand.switch_language(text, self.lang):
            # The page switches language and starts afresh in it (see useVoice: command "lang:<code>").
            return Reply([line(content.lines()["switch_to"][target], self.lang)], self.asking, self.result, f"lang:{target}")
        command = understand.detect_command(text, self.lang)
        thanked = command == "thanks"
        if command == "end" or (thanked and self.result):
            return self._goodbye()
        if command == "repeat":  # nothing said yet: repeat the greeting
            return Reply(self.last_lines or self.greet().lines, self.asking, self.result, command)
        if command == "stop":
            return Reply([], self.asking, self.result, command)
        if command == "restart":
            self.__init__(self.lang)
            return self._say([line(content.lines()["restart"], self.lang)], command=command)
        if not understand.normalize(text):
            return self._say([line(content.lines()["didnt_hear"], self.lang)], keep_asking=True)

        pre = self._name_line(text)
        if not pre and understand.name_cut_off(text, self.lang) and not understand.has_pension_word(text):
            # "నా పేరు..." and the name was lost: ask for it again, keep the question we were asking
            return self._say([line(content.lines()["social"]["name_again"], self.lang)], keep_asking=True)
        found = understand.extract(text, self.lang, self.asking)
        small = understand.small_talk(text, self.lang)
        if not found and not small and understand.is_fragment(text, self.lang) and not understand.social_intent(text):
            return Reply([], self.asking, self.result, "ignore")  # "మే", "జో": a scrap of noise, not an answer: stay quiet
        if small == "rude":
            found = {}  # "तुम बेकार हो" is about the app, not "the office said ineligible"
        if understand.off_topic_question(text, self.lang):
            found, small = {}, "off_topic"  # "how much is my electricity bill?": not "rejected for electricity use"
        if not self.asking and not self.facts and set(found) <= {"office_said"} and understand.said_unknown(text, self.lang):
            found = {}  # "I don't know" before any question: not "the office gave no reason"
        if self.result and understand.said_unknown(text, self.lang):
            found = {k: v for k, v in found.items() if v not in ("unknown", "none")}  # not a correction
        if (not self.result and not found and not (set(self.facts.values()) - {"unknown", "none"})
                and understand.pension_fine(text) and not understand.is_question(text, self.lang)
                and not (small or "").startswith("faq_")):
            # 23:09 live test: "my pension IS coming, but I don't have a ration card". Nothing to diagnose: say so,
            # answer the other scheme if she named one, and stop asking pension questions.
            self.asking = None
            other = self._social_lines("other_scheme_done") if understand.other_scheme(text, self.lang, any_pension=True) else []
            return self._say(pre + other + self._social_lines("no_problem"))
        asked_us = understand.is_question(text, self.lang)
        talk = understand.social_intent(text) if (not found or asked_us) else None
        if talk and talk.startswith("faq_") and not understand.faq_fits(text, self.lang):
            talk = "off_topic"  # "how much money do I have in the bank?": not the pension amount
        if thanked and not found:  # "thank you" before the answer: politeness, not goodbye
            talk = "thanks"
        if not found.get("eligibility_flag") and understand.other_scheme(text, self.lang):
            # "I need a ration card": not a pension fact; say so kindly. (But "my son has a government job" is an
            # eligibility-check answer, not another scheme.)
            found, talk = {}, "other_scheme"
        elif not found and small:  # "what is your name?", "how are you?"
            if small != "annoyed" or self.asking:  # "how many times?" is about OUR questions only when we asked one
                if not (talk and small in ("greeting", "fine")):  # "hello, can you hear me?": answer the question
                    talk = small
            if small == "no_problem" and not self.facts and not self.result:
                # "I have no problem": nothing to diagnose. Say so kindly and stop asking; she may still go on.
                self.asking = None
                return self._say(pre + self._social_lines("no_problem"))
        faq_question = False
        if found and talk and talk.startswith("faq_"):  # "how much is the widow pension?": answer, and keep the fact
            pre += self._social_lines(talk)
            talk = None
            faq_question = True  # ...but don't say "the husband has passed away" back to a question
        if self.asking and self.asking in found and understand.said_unknown(text, self.lang):
            self.guessed.add(self.asking)

        if self.result:  # already answered: a new problem starts a new case; side-talk is answered; else goodbye
            if talk == "documents":  # "which papers?" again: her own list
                return self._say(pre + [documents.documents_line(self._reason(), self.lang, self.facts)], result=self.result)
            if talk in ("off_topic", "other_scheme"):
                talk += "_done"  # not "first, let's finish your pension problem": it is finished
            if talk or pre:
                return self._say(pre + self._social_lines(talk), result=self.result)
            if not found and understand.pension_problem(text):
                # "my mother's pension is not coming either": a new problem, a new case (keep her name)
                name = self.name
                self.__init__(self.lang)
                self.name = name
                return self.hear(text)  # (no result now, so this is heard as the first sentence of the new case)
            if not found:
                short = len(understand.normalize(text).split()) <= 3
                if short and understand._generic_answer(understand.normalize(text), self.lang) in ("yes", "no"):
                    return self._goodbye()  # "సరే" / "ठीक है" / "no": she is done
                # Something we did not understand (often a speech-to-text slip): don't hang up on her.
                return self._say(pre + [line(content.lines()["after_result_unclear"], self.lang)], result=self.result)
            if found.get("pension_type", self.facts.get("pension_type")) == self.facts.get("pension_type"):
                # A correction ("no, she lives with my brother-in-law"): update the facts and answer again.
                self.facts.update(found)
                self.result = None
                self.asking = None
                reply = self.next_step()
                reply.lines = [line(content.lines()["corrected"], self.lang)] + self._acks(found, force=True) + reply.lines
                self.last_lines = reply.lines
                return reply
            name = self.name  # a different pension problem: a new case
            self.__init__(self.lang)
            self.name = name
            found = understand.extract(text, self.lang)

        old_type = self.facts.get("pension_type")
        if (found.get("pension_type") not in (None, old_type) and old_type
                and understand._leading_answer(understand.normalize(text), self.lang) == "no"):
            # "No, it's the old-age pension": she corrected the pension type mid-way. Take the new type (and any
            # other new fact, but not her "no" as an answer to our question) and work out the next step again.
            self.facts.update({k: v for k, v in found.items() if k != self.asking or k == "pension_type"})
            self.asking = None
            reply = self.next_step()
            reply.lines = (pre + [line(content.lines()["corrected"], self.lang)]
                           + self._acks({"pension_type": found["pension_type"]}, force=True) + reply.lines)
            self.last_lines = reply.lines
            return reply

        changed = self._changed(text, found)
        if changed:
            # "Sorry, I am 55" after "I am 65"; "no wait, my husband is alive": she corrected something she told us.
            # Take the new value (or forget the type, to ask again) and work out the next step from the new facts.
            self.facts.update({k: v for k, v in changed.items() if v is not None})
            self.facts.update({k: v for k, v in found.items() if k not in self.facts and k not in changed})  # "..., I am 70"
            for k in [k for k, v in changed.items() if v is None]:
                self.facts.pop(k, None)
                self.reprompted.discard(k)
            self.asking = None
            reply = self.next_step()
            reply.lines = (pre + [line(content.lines()["corrected"], self.lang)]
                           + self._acks({k: v for k, v in changed.items() if v is not None}, force=True) + reply.lines)
            self.last_lines = reply.lines
            return reply

        new = {k: v for k, v in found.items() if k == self.asking or k not in self.facts}
        self.facts.update(new)

        if not found and (self.social < MAX_SOCIAL or (talk or "").startswith("faq_")):  # nothing about the pension
            if talk:  # 1. a known kind of side-talk or a verified answer (offline, instant)
                self.social += 0 if talk.startswith("faq_") else 1  # real questions never use up her turns
                return self._again(pre + (self._social_lines(talk) or [line(content.lines()["dont_know"], self.lang)]))
            if not pre and len(understand.normalize(text).split()) >= 2:
                # 2. anything else: a short natural reply from the cloud model, if configured (else None)
                context = content.facts()[self.asking]["question"]["en"] if self.asking else "Tell me your pension problem."
                ai = chat.reply(text, self.lang, context, self.name)
                if ai:
                    self.social += 1
                    pre.append(ai)
                elif asked_us:  # 3. offline and she asked something: say honestly we don't know
                    self.social += 1
                    return self._again([line(content.lines()["dont_know"], self.lang)])
            elif pre:
                self.social += 1
                return self._again(pre)
        if faq_question:
            self.comforted = True  # no "that is really hard" for a question
            pre += self._acks({k: v for k, v in new.items() if k != "pension_type"})
        else:
            pre += self._acks(new)

        if (not found and not talk and not self.asking and not self.facts and not understand.has_pension_word(text)
                and not understand.problem_said(text, self.lang)):
            # "okay" / "yes" / "aaa" before she said any problem: ask for the problem, not "which pension?" out of nowhere
            return self._say(pre + [line(content.lines()["invite"], self.lang)])

        if self.asking and self.asking not in found and not new:
            # (If she told us something else useful instead, use it: the rules may already have the answer, and if
            # this fact is still needed it will be asked again.)
            if self.asking not in self.reprompted:
                self.reprompted.add(self.asking)
                return self._say(pre + [line(content.facts()[self.asking]["simple"], self.lang)], keep_asking=True)
            last_try = content.facts()[self.asking].get("last_try")
            if last_try and f"{self.asking}:last" not in self.reprompted:
                # The pension type decides everything: never drop it after two tries. Ask once more, one word only.
                self.reprompted.add(f"{self.asking}:last")
                return self._say(pre + [line(last_try, self.lang)], keep_asking=True)
            self.facts[self.asking] = "unknown"  # asked twice: move on kindly rather than ask a third time
            self.guessed.add(self.asking)
            pre.append(line(content.lines()["social"]["skip"], self.lang))

        reply = self.next_step()
        if reply.result:  # the answer starts with its own "Okay, I understand": no extra short "okay" before it
            oks = [line(v, self.lang)["text"] for v in content.lines()["ok_variants"]]
            pre = [l for l in pre if l["text"] not in oks]
        reply.lines = pre + reply.lines
        self.last_lines = reply.lines
        return reply

    def next_step(self) -> Reply:
        action, target = diagnose.decide(self.facts)
        if action == "ask" and self.questions < MAX_QUESTIONS:
            self.asking = target
            self.questions += 1
            self.social = 0
            return self._say([line(content.facts()[target]["question"], self.lang)], asking=target)
        reason = target if action == "diagnose" else content.rules()["fallback"]
        self.asking = None
        likely = bool(self.guessed & set(reason.get("when", {})))  # the answer rests on something she wasn't sure of
        also = diagnose.also_check(self.facts, reason)
        self.result = documents.build_result(reason, self.facts, self.lang, likely=likely, also=also)
        return self._say(documents.spoken_answer(reason, self.lang, likely=likely, facts=self.facts), result=self.result)

    # ---- natural conversation helpers ----------------------------------------------------------------------

    def _changed(self, text: str, found: dict) -> dict:
        """Facts she corrected: {fact: new value, or None to forget it and ask again}.
        - A new age always counts (a number is explicit): "sorry, I am 55" after "I am 65".
        - Another new value counts only with a correction word ("sorry", "actually", "no", "కాదు", "असल में").
        - "My husband is alive" takes back a widow pension type."""
        words = content.lines()
        norm = understand.normalize(text)
        corrects = understand.best_match(norm, words["correction_words"][self.lang], fuzzy=False) > 0 \
            or understand._leading_answer(norm, self.lang) == "no"
        out = {}
        for k, v in found.items():
            old = self.facts.get(k)
            if k == self.asking or old in (None, "unknown", "none") or v in ("unknown", "none") or old == v:
                continue
            if k == "age_ok" or (corrects and k != "pension_type"):
                out[k] = v
        if self.facts.get("pension_type") == "widow" and found.get("pension_type") in (None, "widow") \
                and understand.best_match(norm, words["husband_alive"][self.lang], fuzzy=False) > 0:
            out["pension_type"] = None
        return out

    def _name_line(self, text: str) -> list[dict]:
        """Greet her by name the first time she says it."""
        name = understand.find_name(text, self.lang)
        if not name or name == self.name:
            return []
        self.name = name
        entry = content.lines()["social"]["name"]
        return [{"text": entry[self.lang].replace("{name}", name), "en": entry["en"].replace("{name}", name)}]

    def _reason(self) -> dict:
        rules = content.rules()
        return next((r for r in rules["reasons"] if r["id"] == self.result["reason_id"]), rules["fallback"])

    def _social_lines(self, talk: str | None) -> list[dict]:
        social = content.lines()["social"]
        if talk == "privacy" and chat.available():  # the cloud reply is on: don't say "never goes to the internet"
            return [line(content.lines()["privacy_cloud"], self.lang)]
        if talk in social:
            return [line(social[talk], self.lang)]
        answer = content.answers().get(talk)  # a verified fact ("faq_amount"), with its source
        return [line(answer, self.lang)] if answer else []

    def _acks(self, new: dict, force: bool = False) -> list[dict]:
        """Say back what was understood: one short sentence per new fact, or a short "okay" for a plain answer."""
        acks = content.lines()["acks"]
        said = [line(acks[k][v], self.lang) for k, v in new.items() if v in acks.get(k, {})]
        if force:
            return said[:MAX_ACKS]
        out = []
        if said and not self.comforted and set(new.values()) - {"unknown", "none"} and ("pension_type" in new or "problem" in new or len(said) > 1):
            self.comforted = True
            out.append(line(random.choice(content.lines()["empathy_variants"]), self.lang))
        if len(said) > 1 or (said and self.asking not in new):
            return out + said[:MAX_ACKS]  # she told us something on her own: show we understood it
        if new:
            return out + [line(random.choice(content.lines()["ok_variants"]), self.lang)]
        return out

    def _again(self, lines: list[dict]) -> Reply:
        """After side-talk, come back to the question we were asking (or invite her to tell the problem)."""
        if self.asking:
            fact = content.facts()[self.asking]
            asked = [line(fact[k], self.lang)["text"] for k in ("question", "simple", "last_try") if k in fact]
            if any(l["text"] in asked for l in self.last_lines):
                # The question was the last thing she heard (or cut off): don't say it all again, just point back.
                # "Repeat" still gives the full question.
                reply = self._say(lines + [line(content.lines()["back_short"], self.lang)], keep_asking=True)
                self.last_lines = [line(fact["question"], self.lang)]
                return reply
            back = fact["question"]
        else:
            back = random.choice(content.lines()["greeting_again"])
        return self._say(lines + [line(back, self.lang)], keep_asking=True)

    def _goodbye(self) -> Reply:
        """She is done. Say one polite line; the page stops listening and keeps the result on screen."""
        self.asking = None
        key = "goodbye_done" if self.result else "goodbye"
        return self._say([line(content.lines()[key], self.lang)], result=self.result, command="end")

    def _say(self, lines: list[dict], asking: str | None = None, result: dict | None = None,
             keep_asking: bool = False, command: str | None = None) -> Reply:
        self.last_lines = lines
        return Reply(lines, self.asking if keep_asking else asking, result, command)

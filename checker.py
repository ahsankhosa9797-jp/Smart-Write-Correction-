"""Error detection using LanguageTool and spaCy."""
import os
from functools import lru_cache
from pathlib import Path

import language_tool_python
import spacy

# Reuse the LanguageTool copy that is already downloaded
folders = sorted(Path.home().glob(".cache/language_tool_python/LanguageTool-*"))
if folders:
    os.environ["LTP_JAR_DIR_PATH"] = str(folders[-1])

SKIP = {"STYLE", "REDUNDANCY", "PLAIN_ENGLISH"}  # no rewriting of content
PLURAL_VERB = {"was": "were", "is": "are", "has": "have"}


@lru_cache(maxsize=1)
def get_tools():
    """Load the heavy models once, on first use."""
    return language_tool_python.LanguageTool("en-US"), spacy.load("en_core_web_sm")


def make_error(start, end, text, kind, message, suggestions):
    return {"start": start, "end": end, "original": text[start:end], "type": kind,
            "message": message, "suggestions": suggestions}


def classify(match):
    category = match.category
    if match.ruleIssueType == "misspelling":
        return "spelling"
    if category == "CASING":
        return "capitalization"
    if category in ("PUNCTUATION", "TYPOGRAPHY"):
        return "punctuation"
    if "FRAGMENT" in match.ruleId or "RUN_ON" in match.ruleId:
        return "sentence-structure"
    return "grammar"  # includes word-usage mistakes


def language_tool_errors(tool, text):
    return [make_error(m.offset, m.offset + m.errorLength, text, classify(m),
                       m.message, m.replacements[:3])
            for m in tool.check(text) if m.category not in SKIP]


def grammar_rules(doc, text):
    """spaCy rules for mistakes LanguageTool can miss."""
    found = []
    for token in doc:
        word = token.lower_
        start, end = token.idx, token.idx + len(token)
        if word in PLURAL_VERB:
            head = token.head if token.dep_ in ("aux", "auxpass") else token
            if any(c.dep_ in ("nsubj", "nsubjpass") and c.tag_ in ("NNS", "NNPS")
                   and c.i < token.i for c in head.children):
                found.append(make_error(start, end, text, "grammar",
                             "A plural subject needs a plural verb.", [PLURAL_VERB[word]]))
        if (word == "there" and 0 < token.i < len(doc) - 1
                and doc[token.i - 1].pos_ == "ADP" and doc[token.i + 1].pos_ == "NOUN"):
            found.append(make_error(start, end, text, "grammar",
                         "Word usage: use 'their' to show possession.", ["their"]))
    return found


def structure_rules(doc, text):
    """Fragments, comma splices and very long sentences."""
    found = []
    for sent in doc.sents:
        words = [t for t in sent if t.is_alpha]
        if len(words) < 3 or sent.text.rstrip()[-1] not in ".!?":
            continue  # headings and list items are left alone
        start, end = sent.start_char, sent.end_char
        has_verb = any(t.pos_ in ("VERB", "AUX") for t in sent)
        lone_clause = (sent[0].dep_ == "mark" and sent[0].head == sent.root
                       and sent[0].tag_ == "IN")
        if not has_verb or lone_clause:
            found.append(make_error(start, end, text, "sentence-structure",
                         "Possible sentence fragment: complete the main idea.", []))
            continue
        for t in sent:
            nxt = t.i + 1
            if (t.text == "," and nxt < sent.end
                    and doc[nxt].lower_ in ("i", "he", "she", "it", "we", "they")
                    and doc[nxt].dep_ in ("nsubj", "nsubjpass")
                    and sent[0].dep_ not in ("mark", "advmod", "prep")
                    and any(x.pos_ in ("VERB", "AUX") for x in doc[sent.start:t.i])):
                word = doc[nxt].text
                found.append(make_error(t.idx, doc[nxt].idx + len(word), text,
                             "sentence-structure",
                             "Run-on sentence: two sentences are joined by a comma.",
                             [". " + word[0].upper() + word[1:]]))
                break
        else:
            if len(words) > 45:
                found.append(make_error(start, end, text, "sentence-structure",
                             "Possible run-on: split this long sentence.", []))
    return found


def overlaps(a, b):
    return a["start"] < b["end"] and b["start"] < a["end"]


def analyze(paragraphs):
    tool, nlp = get_tools()
    results = []
    for number, text in enumerate(paragraphs):
        if not text.strip():
            continue
        doc = nlp(text)
        chosen = []
        # Earlier sources win when two errors cover the same characters.
        for error in (language_tool_errors(tool, text) + grammar_rules(doc, text)
                      + structure_rules(doc, text)):
            # Whole-sentence warnings have no fix, so they may overlap word errors.
            is_note = error["type"] == "sentence-structure" and not error["suggestions"]
            if is_note or not any(overlaps(error, c) for c in chosen if c["suggestions"]):
                chosen.append(error)
        for error in sorted(chosen, key=lambda e: e["start"]):
            results.append({**error, "paragraph": number, "id": len(results)})
    return results

"""Stop the build if a real name, a place, an address, an email or a phone number would reach guests."""
import re

from quiz import plain

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"(?<![\w-])\+?\(?\d[\d ().-]{5,}\d{3}(?![\w-])")
STREET = re.compile(r"\b\d{1,5}\s+(?:[A-Z][\w']*\s+){1,3}(?:Street|St|Road|Rd|Avenue|Ave|Lane|Ln|Drive|Dr|Court|Ct|Boulevard|Blvd|Way|Place|Pl|Close|Crescent|Terrace)\b\.?")
COORDS = re.compile(r"-?\d{1,3}\.\d{4,}\s*,\s*-?\d{1,3}\.\d{4,}")
ASK = 'Add "private": {"names": [...], "places": [...]} to quiz.json: ask the host for the names of real people ([] if none).'


class Leak(Exception):
    pass


def check_list(quiz):
    p = quiz.get("private")
    if not isinstance(p, dict) or not isinstance(p.get("names"), list):
        raise Leak("The private list is missing. " + ASK)


def blocked(quiz):
    """Whole names, and each part of a name, so a first name alone is caught too."""
    out = set()
    for entry in quiz["private"]["names"] + quiz["private"].get("places", []):
        out.add(entry)
        out.update(part for part in re.split(r"\s+", entry) if len(part) > 2 and part.lower() not in ("the", "and"))
    return out


def scan(where, texts, quiz, kinds=(EMAIL, PHONE, STREET, COORDS)):
    """texts: every string guests can read there. Raises Leak naming what was found."""
    check_list(quiz)
    hits = []
    for text in texts:
        flat = plain(text)
        hits += [w for w in blocked(quiz) if re.search(rf"(?<!\w){re.escape(plain(w))}(?!\w)", flat)]
        for kind in kinds:
            hits += kind.findall(str(text))
    if hits:
        raise Leak(f"STOP: {where} would show guests something private: {', '.join(sorted(set(hits)))}. "
                   "Change the wording in quiz.json (or the timeline's say line).")


def strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from strings(v)

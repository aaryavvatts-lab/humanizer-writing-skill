#!/usr/bin/env python3
"""ai_marks.py: find AI writing patterns and strip text watermark carriers from AI-written text.

Standard library only (Python 3.8+). No network, no external service.

Commands
  scan  FILE|-            Report AI-pattern signals in prose (vocabulary, stock phrases,
                          rhythm, punctuation variety, narrative tells, hidden characters).
  clean FILE|- [-o OUT]   Layer A: remove invisible Unicode carriers (zero-width, bidi,
                          tag chars, variation selectors, private use, noncharacters),
                          normalize exotic spaces, optional straight quotes / homoglyphs /
                          full forms (I'm -> I am).

Layer B (statistical token-sampling watermarks such as SynthID-Text) cannot be removed
by a script. It is weakened only by rewriting the wording, which the skill does.
"""
import argparse
import os
import re
import statistics
import sys
import unicodedata

# ---------------------------------------------------------------- Layer A data

ZW_FAMILY = {0x200B: "ZWSP", 0x200C: "ZWNJ", 0x200D: "ZWJ", 0x2060: "WORD JOINER",
             0xFEFF: "BOM/ZWNBSP", 0x180E: "MONGOLIAN VOWEL SEP", 0x00AD: "SOFT HYPHEN",
             0x034F: "COMBINING GRAPHEME JOINER", 0x061C: "ARABIC LETTER MARK",
             0x115F: "HANGUL CHOSEONG FILLER", 0x1160: "HANGUL JUNGSEONG FILLER",
             0x3164: "HANGUL FILLER", 0xFFA0: "HALFWIDTH HANGUL FILLER",
             0x2061: "FUNCTION APPLICATION", 0x2062: "INVISIBLE TIMES",
             0x2063: "INVISIBLE SEPARATOR", 0x2064: "INVISIBLE PLUS"}
BIDI = set(range(0x202A, 0x202F)) | set(range(0x2066, 0x206A)) | {0x200E, 0x200F}
EXOTIC_SPACES = {0x00A0, 0x1680, 0x2000, 0x2001, 0x2002, 0x2003, 0x2004, 0x2005, 0x2006,
                 0x2007, 0x2008, 0x2009, 0x200A, 0x202F, 0x205F, 0x3000}
QUOTES = {"“": '"', "”": '"', "„": '"', "‟": '"', "″": '"',
          "‘": "'", "’": "'", "‚": "'", "‛": "'", "′": "'"}
# Cyrillic / Greek letters that look identical to Latin ones.
HOMOGLYPHS = {"а": "a", "е": "e", "о": "o", "р": "p", "с": "c", "у": "y", "х": "x",
              "і": "i", "ј": "j", "ѕ": "s", "ԁ": "d", "ɡ": "g", "һ": "h", "ӏ": "l",
              "А": "A", "В": "B", "Е": "E", "К": "K", "М": "M", "Н": "H", "О": "O",
              "Р": "P", "С": "C", "Т": "T", "Х": "X", "У": "Y", "І": "I", "Ј": "J",
              "Ѕ": "S", "ο": "o", "α": "a", "ν": "v", "ρ": "p", "τ": "t", "Ο": "O",
              "Α": "A", "Β": "B", "Ε": "E", "Ζ": "Z", "Η": "H", "Ι": "I", "Κ": "K",
              "Μ": "M", "Ν": "N", "Ρ": "P", "Τ": "T", "Χ": "X", "Υ": "Y"}


def _kind(cp):
    if cp in ZW_FAMILY:
        return "zero-width/invisible"
    if cp in BIDI:
        return "bidi control"
    if 0xE0000 <= cp <= 0xE007F:
        return "tag character"
    if 0xFE00 <= cp <= 0xFE0F or 0xE0100 <= cp <= 0xE01EF:
        return "variation selector"
    if 0xE000 <= cp <= 0xF8FF or 0xF0000 <= cp <= 0xFFFFD or 0x100000 <= cp <= 0x10FFFD:
        return "private use"
    if 0xFDD0 <= cp <= 0xFDEF or (cp & 0xFFFE) == 0xFFFE:
        return "noncharacter"
    if cp == 0x2065 or 0xFFF0 <= cp <= 0xFFF8 or 0xE0080 <= cp <= 0xE0FFF:
        return "reserved ignorable"
    if cp in EXOTIC_SPACES:
        return "exotic space"
    return None


def _is_emoji(ch):
    if not ch:
        return False
    cp = ord(ch)
    return (0x1F000 <= cp <= 0x1FAFF or 0x2600 <= cp <= 0x27BF or 0x2300 <= cp <= 0x23FF
            or 0x2B00 <= cp <= 0x2BFF or cp in (0x00A9, 0x00AE, 0x203C, 0x2049, 0x2122))


def _load_bearing(text, i):
    """Keep ZWJ / VS16 that glue emoji, and ZWNJ/ZWJ inside complex scripts."""
    cp = ord(text[i])
    prev = text[i - 1] if i > 0 else ""
    nxt = text[i + 1] if i + 1 < len(text) else ""
    if cp in (0xFE0F, 0xFE0E) and _is_emoji(prev):
        return True
    if cp == 0x200D and (_is_emoji(prev) or prev == "️") and _is_emoji(nxt):
        return True
    if cp in (0x200C, 0x200D) and prev and nxt and not prev.isascii() and not nxt.isascii():
        cat = unicodedata.category(prev)
        if cat.startswith("L") or cat.startswith("M"):
            return True
    if 0xE0020 <= cp <= 0xE007F and i > 0:  # flag tag sequences after U+1F3F4
        j = i - 1
        while j >= 0 and 0xE0020 <= ord(text[j]) <= 0xE007F:
            j -= 1
        if j >= 0 and ord(text[j]) == 0x1F3F4:
            return True
    return False


def find_hidden(text):
    hits = {}
    for i, ch in enumerate(text):
        k = _kind(ord(ch))
        if k and not _load_bearing(text, i):
            hits.setdefault(k, []).append(i)
    return hits


def layer_a_clean(text, quotes=False, homoglyphs=False, nfkc=False):
    out, counts = [], {}
    for i, ch in enumerate(text):
        k = _kind(ord(ch))
        if k and not _load_bearing(text, i):
            counts[k] = counts.get(k, 0) + 1
            if k == "exotic space":
                out.append(" ")
            continue
        out.append(ch)
    text = "".join(out)
    if quotes:
        n = sum(text.count(q) for q in QUOTES)
        if n:
            counts["curly quotes straightened"] = n
            for q, r in QUOTES.items():
                text = text.replace(q, r)
    if homoglyphs:
        n = 0
        chars = list(text)
        for i, ch in enumerate(chars):
            if ch in HOMOGLYPHS:
                near = chars[max(0, i - 3):i] + chars[i + 1:i + 4]
                if any(c.isascii() and c.isalpha() for c in near):
                    chars[i] = HOMOGLYPHS[ch]
                    n += 1
        text = "".join(chars)
        if n:
            counts["homoglyphs fixed"] = n
    if nfkc:
        new = unicodedata.normalize("NFKC", text)
        if new != text:
            counts["NFKC normalized"] = True
        text = new
    return text, counts

# ---------------------------------------------------------------- scan data

AI_WORDS = set("""
additionally align aligns bolster bolstered boasts captivating commendable comprehensive
compelling crucial crucially curated delve delves delving dynamic elevate elevates
embark embarks embody embodies embrace embraces emphasizing empower empowers endeavor
enduring enhance enhances enhancing ensure ensuring evolving exemplifies exemplify
fostering foster fosters garner garnered groundbreaking harness harnessing highlighting
illuminate illuminates indelible intricate intricacies interplay intertwined invaluable
journey kaleidoscope landscape leverage leveraging meticulous meticulously multifaceted
navigate navigating nestled notably nuanced palpable paramount pivotal poignant profound
profoundly quietly realm realms reimagine resonate resonates resilience robust seamless
seamlessly showcase showcases showcasing solace symphony tapestry testament transcend
transformative underscore underscores underscoring unleash unlock unlocks unravel
unwavering vibrant whimsical amidst camaraderie unspoken fleeting grapple ignite
cacophony genuinely truly universally dependable steady
""".split())

AI_PHRASES = [
    r"\bit'?s not (just|only|merely|about) [^.?!]{1,60}[,;:]? (it'?s|but)\b",
    r"\bnot only\b[^.?!]{1,80}\bbut also\b",
    r"\bin today'?s (fast-paced|digital|modern|ever-changing)\b",
    r"\b(in|within) the (dynamic|ever-evolving|evolving|rapidly changing) (world|landscape)\b",
    r"\bhere'?s (the thing|why|what|how)\b", r"\bthat'?s the real\b",
    r"\b(a|an) (testament|reminder|cautionary tale|glimpse) (to|of|into)\b",
    r"\bshed(s)? light on\b", r"\bpav(e|es|ed|ing) the way\b",
    r"\bplay(s|ed)? a (crucial|pivotal|key|vital|significant) role\b",
    r"\bit is (important|essential|crucial|worth noting) (to note )?that\b", r"\bit'?s worth noting\b",
    r"\bwhen it comes to\b", r"\bin a world where\b", r"\bat the end of the day\b",
    r"\b(in conclusion|in summary|to sum up|overall),", r"^\s*remember,", r"\bultimately,",
    r"\bcouldn'?t (help but|shake the feeling)\b", r"\ba sense of (purpose|peace|belonging|calm)\b",
    r"\b(close|closing) the loop\b", r"\bmove the needle\b", r"\bmake an impact\b", r"\bbridge the gap\b",
    r"\bserves? as (a|an|the)\b", r"\bstands? as (a|an|the)\b",
    r"\bshould (be treated|be read|be understood) as\b[^.]{0,60}\brather than\b",
    r"\bdoes not (establish|confirm|prove) that\b", r"\bshould not be confused with\b",
    r"\b(i hope this helps|let me know if|great question|as an ai)\b", r"\bcertainly!",
    r"\bas of my (last|latest) (update|knowledge)\b",
    r"\bno [a-z]+\. no [a-z]+\.", r"\b(the result|the secret|the problem|the answer)\?",
    r"\bhonestly\?", r"\bthroughout (human )?history\b", r"\bcannot be overstated\b",
    r"\bfar-reaching (implications|consequences|effects)\b", r"\b(more|further) research is needed\b",
    r"\bunderscores? the importance\b", r"\bin today'?s (society|world)\b", r"\brapidly (evolving|changing)\b",
    r"\bon the one hand\b", r"\b(sure|certainly|of course)[,!] here('?s| is)\b", r"\bhere is (your|the|a) (revised|updated|polished|improved)\b",
    r"\bi hope this email finds you\b", r"\bat your earliest convenience\b", r"\bturning points?\b", r"\bchanged (the world|history|\w+) forever\b",
]
IMPORTANCE = r"\b(important|significant|essential|crucial|vital|fundamental|critical|key|pivotal|foundational|instrumental)\b"
TRIAD = r"\b[\w'-]+(?: [\w'-]+){0,3}, [\w'-]+(?: [\w'-]+){0,3},? (?:and|or) [\w'-]+"

BODY_EMOTION = (r"\b(chest (tightened|tight|ached)|heart (pounded|pounding|raced|racing|hammered|sank|clenched)"
                r"|breath (caught|hitched)|stomach (dropped|churned|knotted|twisted)|throat (tightened|closed)"
                r"|pulse (quickened|raced)|cold sweat|knot in (my|his|her|their) stomach"
                r"|jaw (clenched|tightened)|hands (trembled|shook))\b")
SMELL = r"\b(smell(ed|s)?|scent(s|ed)?|aroma|odor|odour|fragrance|reek(ed)?|whiff)\b"
MORAL = (r"\b(i (realized|learned|understood) (that|then)|taught me|the lesson|in that moment,? i"
         r"|i finally understood|made (my )?peace with|it was a reminder|reminded me that"
         r"|what truly matters|the true meaning)\b")
AI_NAMES = r"\b(Emily|Sarah|Elara|Lily|Maya|Marcus|Eli|Dr\.? Chen|Mr\.? Henderson|Willow Creek|Elena|Aria|Zara)\b"
EMOTION_LABEL = (r"\b(i|he|she|they|we) (was|were|felt|got) (so |really |very |kind of )?"
                 r"(scared|afraid|nervous|angry|mad|sad|happy|annoyed|embarrassed|jealous|worried|excited"
                 r"|confused|tired|bored|upset|frustrated|proud|lonely|relieved)\b")


# ---------------------------------------------------------------- plain-English checks

FULL = [(r"\bcan't\b", "cannot"), (r"\bwon't\b", "will not"), (r"\bshan't\b", "shall not"),
        (r"\bain't\b", "is not"), (r"\blet's\b", "let us"), (r"\bI'm\b", "I am"),
        (r"\b(it|that|there|here|what|who|where)'s (?=(?:been|got|gotten|had|made|become)\b)", r"\1 has "),
        (r"\b(it|that|there|here|what|where)'s\b", r"\1 is"),
        (r"(\w+)n't\b", r"\1 not"), (r"(\w+)'re\b", r"\1 are"), (r"(\w+)'ve\b", r"\1 have"),
        (r"(\w+)'ll\b", r"\1 will")]
CONTR = (r"\b(?:\w+n't|\w+'(?:re|ve|ll|m|d)|(?:it|that|there|here|what|who|where|he|she|let|how|when)'s)\b")


def _outside_quotes(text, fn):
    """Apply fn only outside "double quotes", so quoted words are never changed."""
    return "".join(p if i % 2 else fn(p) for i, p in enumerate(re.split(r'("[^"\n]*"|\u201c[^\u201d\n]*\u201d)', text)))


def full_forms(text):
    n = [0]

    def fix(part):
        part = part.replace("\u2019", "'")
        for pat, rep in FULL:
            def sub(m, rep=rep):
                n[0] += 1
                new = m.expand(rep)
                return new[0].upper() + new[1:] if m.group(0)[0].isupper() else new
            part = re.sub(pat, sub, part, flags=re.I)
        return part
    return _outside_quotes(text, fix), n[0]


def _syllables(w):
    w = re.sub(r"[^a-z]", "", w.lower())
    if len(w) <= 3:
        return 1
    w = re.sub(r"(?:[^laeiouy]es|[^laeiouytd]ed|[^laeiouy]e)$", lambda m: m.group(0)[0], w)
    return max(1, len(re.findall(r"[aeiouy]+", w)))


def _swaps():
    """Single-word swaps read from references/plain-word-swaps.md (one source for both)."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "plain-word-swaps.md")
    out = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                c = [x.strip() for x in line.strip().strip("|").split("|")]
                if not line.startswith("|") or len(c) != 2 or c[0].startswith(("-", "Instead")):
                    continue
                for w in re.sub(r"\(.*?\)", "", c[0]).split("/"):
                    if w.strip():
                        out[w.strip().lower()] = c[1]
    except OSError:
        pass
    return out


def _sentences(text):
    flat = re.sub(r"\s+", " ", text)
    parts = re.split(r"(?<=[.!?])\s+(?=[\"'(\[]?[A-Z0-9])", flat)
    return [p.strip() for p in parts if p.strip()]


def _paragraphs(text):
    return [p for p in re.split(r"\n\s*\n", text) if p.strip()]


def scan(text):
    words = re.findall(r"[A-Za-z'’]+", text)
    nw = max(len(words), 1)
    rep, flags = ["# ai_marks scan  (%d words)" % nw], []

    def section(title):
        rep.append("\n## " + title)

    section("Hidden characters / watermark carriers (Layer A)")
    hidden = find_hidden(text)
    if hidden:
        for k, v in hidden.items():
            rep.append("- %s: %d" % (k, len(v)))
        flags.append("hidden Unicode present: run `clean`")
    else:
        rep.append("- none found")
    hg = [c for c in text if c in HOMOGLYPHS]
    if hg:
        rep.append("- possible homoglyphs (Cyrillic/Greek lookalikes): %d" % len(hg))

    section("Punctuation")
    dashes = text.count("—") + text.count("–") + len(re.findall(r" -- | - ", text))
    curly = sum(text.count(q) for q in QUOTES)
    semis, colons = text.count(";"), len(re.findall(r":(?!//)", text))
    parens, qmarks, excl = text.count("("), text.count("?"), text.count("!")
    md = len(re.findall(r"\*\*|^#{1,6} |`", text, re.M))
    rep.append("- em/en/spaced dashes: %d%s" % (dashes, "  <- remove" if dashes else ""))
    rep.append("- curly quotes: %d" % curly)
    rep.append("- semicolons %d | colons %d | parentheses %d | ? %d | ! %d" % (semis, colons, parens, qmarks, excl))
    rep.append("- markdown symbols (**, #, `): %d" % md)
    if dashes:
        flags.append("%d dash(es)" % dashes)
    if md:
        flags.append("markdown bleed-through")
    inside = [p for p in re.findall(r"\(([^()]*[A-Za-z]{2,}[^()]*)\)", text)
              if not re.fullmatch(r"[\"\u201c]?[A-Z][^()]{0,60}?\s\d+[a-z]?|[^()]*\b(?:19|20)\d\d[a-z]?", p.strip())]
    if inside:
        flags.append("%d parenthesis with words in it: work it into the sentence %s" % (len(inside), [p[:40] for p in inside[:5]]))

    section("Rhythm (burstiness)")
    sents = _sentences(text)
    lens = [len(s.split()) for s in sents]
    if len(lens) >= 3:
        mean = statistics.mean(lens)
        sd = statistics.pstdev(lens)
        cv = sd / mean if mean else 0
        band = sum(1 for n in lens if 8 <= n <= 20) / len(lens)
        short = sum(1 for n in lens if n <= 5)
        long_ = sum(1 for n in lens if n >= 30)
        rep.append("- sentences %d | mean %.1f words | stdev %.1f | variation (CV) %.2f" % (len(lens), mean, sd, cv))
        rep.append("- in the 8-20 word band: %d%% | very short (<=5): %d | long (>=30): %d" % (band * 100, short, long_))
        if cv < 0.30 and len(lens) >= 6:
            flags.append("sentences are all about the same length (CV %.2f): join two related ones with and/but/so/because" % cv)
        runs = sum(1 for a, b in zip(lens, lens[1:]) if a <= 8 and b <= 8)
        if len(lens) >= 5 and (runs >= 2 or mean < 11):
            flags.append("choppy (%d short sentences back to back, average %.0f words): join related ideas so it flows" % (runs, mean))
        if mean > 24:
            flags.append("sentences run long (average %.0f words): split some" % mean)
        starts = [s.split()[0].lower().strip("\"'(") for s in sents if s.split()]
        common = max(set(starts), key=starts.count) if starts else ""
        if len(starts) >= 6 and starts.count(common) / len(starts) > 0.3:
            flags.append("%d%% of sentences start with '%s'" % (100 * starts.count(common) // len(starts), common))
    else:
        rep.append("- too few sentences to measure")
    paras = _paragraphs(text)
    if len(paras) >= 3:
        pl = [len(p.split()) for p in paras]
        pm = statistics.mean(pl)
        pcv = statistics.pstdev(pl) / pm if pm else 0
        rep.append("- paragraphs %d | word counts %s | variation %.2f" % (len(pl), pl, pcv))
        if pcv < 0.25:
            flags.append("paragraphs are all about the same length")
        if pl[-1] >= max(pl[:-1]) and pl[-1] > 60:
            flags.append("conclusion is the longest paragraph (AI tell): shorten it")

    section("Plain English (target: 10th grade or lower)")
    found = []
    _outside_quotes(text.replace("\u2019", "'"), lambda p: found.extend(re.findall(CONTR, p, re.I)) or p)
    rep.append("- contractions outside quotes: %d %s" % (len(found), sorted(set(found))[:12] if found else ""))
    if found:
        flags.append("%d contraction(s) to write out in full: run `clean --full-forms`, fix the rest by hand" % len(found))
    syl = [_syllables(w) for w in words]
    ns = max(len(sents), 1)
    grade = 0.39 * nw / ns + 11.8 * sum(syl) / nw - 15.59
    rep.append("- reading grade (Flesch-Kincaid): %.1f" % grade)
    if grade > 10 and nw >= 60:
        flags.append("reading grade %.1f is above 10: use shorter words and split long sentences" % grade)
    longw = {}
    for w, k in zip(words, syl):
        if k >= 4 and w[0].islower():
            longw[w.lower()] = longw.get(w.lower(), 0) + 1
    if longw:
        rep.append("- long words (keep only what the topic needs): %s" % ", ".join(sorted(longw)[:25]))
    low = " " + re.sub(r"[^a-z ]+", " ", text.lower()) + " "
    sw = [(k, v) for k, v in _swaps().items()
          if re.search(r" %s(?:e|es|ed|s|d|ing)? " % re.escape(k[:-1] if k.endswith("e") else k), low)]
    for k, v in sw[:25]:
        rep.append("- swap: %s -> %s" % (k, v))
    if sw:
        flags.append("%d fancy word(s) with a plain swap listed above" % len(sw))

    section("AI vocabulary")
    hits = {}
    for w in words:
        w = w.lower().strip("'’")
        if w in AI_WORDS:
            hits[w] = hits.get(w, 0) + 1
    if hits:
        rep.append("- " + ", ".join("%s x%d" % (k, v) for k, v in sorted(hits.items(), key=lambda x: -x[1])))
        dens = 1000.0 * sum(hits.values()) / nw
        rep.append("- density: %.1f per 1,000 words" % dens)
        if dens > 4 or sum(hits.values()) >= 3:
            flags.append("AI vocabulary: %s" % ", ".join(sorted(hits)))
    else:
        rep.append("- none from the watch list")

    section("Stock phrases and sentence templates")
    straight = text
    for q, r in QUOTES.items():
        straight = straight.replace(q, r)
    ph = []
    for pat in AI_PHRASES:
        for m in re.finditer(pat, straight, re.I | re.M):
            ph.append(m.group(0).strip())
    if ph:
        for p in ph[:40]:
            rep.append('- "%s"' % p)
        flags.append("%d stock phrase(s)/template(s)" % len(ph))
    else:
        rep.append("- none found")

    section("Repeating and listing")
    imp = re.findall(IMPORTANCE, text, re.I)
    tri = re.findall(TRIAD, text)
    rep.append("- importance words: %d | lists of three: %d" % (len(imp), len(tri)))
    if len(imp) >= 3 and 1000.0 * len(imp) / nw > 8:
        flags.append("says things are important %d times: give the fact that shows it, or cut it" % len(imp))
    if len(tri) >= 3:
        flags.append("%d lists of three: change some to two items or one" % len(tri))

    section("Narrative tells (StoryScope; matter most in stories and personal essays)")
    be = re.findall(BODY_EMOTION, text, re.I)
    el = re.findall(EMOTION_LABEL, text, re.I)
    sm = re.findall(SMELL, text, re.I)
    mo = [m.group(0) for m in re.finditer(MORAL, text, re.I)]
    nm = sorted(set(m.group(0) for m in re.finditer(AI_NAMES, text)))
    rep.append("- emotion through body sensations: %d | emotion named plainly: %d" % (len(be), len(el)))
    rep.append("- smell references: %d" % len(sm))
    rep.append("- lesson/moral statements: %d %s" % (len(mo), mo[:5] if mo else ""))
    rep.append("- default AI names: %s" % (", ".join(nm) if nm else "none"))
    if len(be) >= 2 and len(be) > len(el):
        flags.append("emotions shown through the body more than named (81% AI vs 38% human): name some plainly")
    if len(sm) >= 2:
        flags.append("several smell references (82% of AI stories vs 57% human)")
    if mo:
        flags.append("stated lesson/moral: let events carry the theme")
    if nm:
        flags.append("default AI names: %s (only change names you invented, never the writer's)" % ", ".join(nm))

    section("Summary: fix these")
    if flags:
        rep.extend("- " + f for f in flags)
    else:
        rep.append("- no mechanical flags. Still read for structure: stated theme, tidy ending, generic examples, no real names.")
    rep.append("\nNote: this is a pattern checklist, not an AI detector. No tool can certify text as human.")
    return "\n".join(rep)

# ---------------------------------------------------------------- CLI


def _read(src):
    if src == "-":
        return sys.stdin.read()
    with open(src, encoding="utf-8", errors="replace") as f:
        return f.read()


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    sub.required = True
    s = sub.add_parser("scan", help="report AI-writing patterns")
    s.add_argument("src")
    c = sub.add_parser("clean", help="Layer A: strip invisible Unicode watermark carriers")
    c.add_argument("src")
    c.add_argument("-o", "--out")
    c.add_argument("--quotes", action="store_true", help="straighten curly quotes")
    c.add_argument("--homoglyphs", action="store_true", help="fix Cyrillic/Greek lookalikes next to Latin letters")
    c.add_argument("--nfkc", action="store_true", help="NFKC-normalize (fullwidth letters etc.)")
    c.add_argument("--full-forms", action="store_true", help="write out contractions (I'm -> I am) outside quotes")
    c.add_argument("--in-place", action="store_true")
    a = ap.parse_args(argv)

    if a.cmd == "scan":
        print(scan(_read(a.src)))
    elif a.cmd == "clean":
        text = _read(a.src)
        new, counts = layer_a_clean(text, a.quotes, a.homoglyphs, a.nfkc)
        if a.full_forms:
            new, k = full_forms(new)
            if k:
                counts["contractions written out"] = k
        target = a.src if (a.in_place and a.src != "-") else a.out
        if target:
            with open(target, "w", encoding="utf-8") as f:
                f.write(new)
            print("wrote %s" % target, file=sys.stderr)
        else:
            sys.stdout.write(new)
        print("removed/changed: %s" % (counts or "nothing"), file=sys.stderr)
        left = text.count("—") + text.count("–")
        if left:
            print("note: %d em/en dash(es) left on purpose: rewrite those sentences by hand" % left, file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())

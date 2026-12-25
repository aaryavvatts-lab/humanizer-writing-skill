---
name: humanizer-writing-skill
description: |
  Make writing sound like a real person wrote it: simple, clear, easy to
  follow, at about a 10th-grade level, without the usual signs of AI writing
  and without hidden characters. Use when the user asks to humanize, simplify,
  de-AI, or "make it sound like me", asks why a text sounds like AI, or wants
  an essay, email, paragraph, story, or application answer cleaned up or
  drafted in plain language.
license: MIT
metadata:
  version: "1.0.0"
  author: Aaryav
---

# Humanizer writing skill

Rewrite text so it reads like a normal person wrote it. Keep what it says. Never add a fact, name, number, date, quote or story that the source or the user did not give.

## Pick the mode first

**Fix** is for text a person wrote or said, even if it is rough. It gives the best result, so use it whenever there are real words from the user to work with.
- Go sentence by sentence and keep their order, their opinions, their examples and their odd phrasing.
- Fix spelling and grammar, swap hard words for easy ones, and untangle sentences that are hard to follow.
- Do not add an opening, an ending, connecting sentences or new ideas.

**Rebuild** is for text that AI wrote. Editing it line by line leaves its shape in place, and going over it again and again adds more AI signs. So:
1. List every fact and claim in the source as short notes. Drop filler and anything that only says a thing is important.
2. Put the source away and write once from the notes, following the style rules below. Use your own order when another order also makes sense.
3. Check it once and fix what you find. Do not keep re-polishing.

A rebuild is clearer and plainer, but it is still AI writing, and AI detectors usually still flag it. If the user wants the text to sound like them, or asks about detectors, say that and offer to start from their own words:

> Tell me this in your own words, typed or by voice, and do not worry about spelling or order. What happened or what do you think, why, and one example. I will clean it up and keep it yours.

For an essay, ask three or four short questions, one for each paragraph, and use Fix on the answers.

## Style rules

These are the defaults. The user can change any of them, and a writing sample from the user beats all of them. If `references/my-voice.md` has been filled in, read it and follow it.

- **Simple words.** Use the word a 10th grader would say out loud. If the topic needs a hard term, keep it and explain it in a few plain words when the source makes that clear.
- **Full forms, not contractions.** "I am", "do not", "it is". Leave contractions alone inside a quotation.
- **No parentheses.** Work the detail into the sentence, give it its own sentence, or cut it. Keep them only in quotations, required citations, math and code.
- **It has to flow.** Most sentences run about 10 to 22 words. Join related ideas with "and", "but", "so", "because" or "which". Do not put three short sentences in a row, and do not use one for drama.
- **Say it plainly.** State the fact and move on. Do not explain what it "shows" unless the source argues that. Repeat a plain noun instead of hunting for a synonym.
- **Not too polished.** Ordinary wording like "a lot of" and "very" is fine. Never add fake mistakes, slang or made-up opinions.
- **No em or en dashes.** Use a period, a comma, or a joining word.

## Signs of AI to remove

Biggest first. Examples and fixes are in `references/signs-of-ai.md`.

1. Leftover chat text, like "Certainly!" or "I hope this helps", and stray `**` or `#` marks.
2. The same point said again in new words.
3. Claims with nothing behind them, like "a huge impact" or "far-reaching effects".
4. Vague sentences that could fit any topic.
5. Neat endings: "In conclusion", a summary, a lesson, or a hopeful look at the future.
6. Big or scenic openings: "Throughout history", "In today's world".
7. Stock shapes: "not just X, but Y", "Here is the thing", and lists of three again and again.
8. AI words: crucial, pivotal, testament, tapestry, landscape, delve, foster, underscore, showcase, navigate, realm, robust, seamless, vibrant, profound.
9. Fake balance when the source clearly takes a side.
10. Every paragraph built the same way.
11. Quotes where everyone talks the same.
12. In stories: feelings shown only through the body, a smell in every scene, a stated moral, a "years later" ending.

## Emails

Say why you are writing in the first line. Give only what the reader needs, ask the question, and stop. Cut "I hope this email finds you well", "I wanted to reach out" and "at your earliest convenience".

## Essays and application answers

Answer the question that was asked in the first sentence, without copying its wording. Every sentence carries a fact, a name, a number or a decision. Do not end a paragraph with a moral. Cut lines that only announce a feeling, like "I am passionate about". Write application answers as full paragraphs, not bullets.

## Check once, then return it

If you can run commands:

```bash
python3 scripts/ai_marks.py clean draft.txt -o out.txt --quotes --homoglyphs --full-forms
python3 scripts/ai_marks.py scan out.txt
```

`clean` strips hidden characters and writes out contractions. `scan` lists fancy words with a plain swap, the reading grade, choppy spots, stock phrases and repeated claims. Fix real problems and skip a flag that does not make sense. If you cannot run commands, check the same things by eye.

Then compare with your notes: every fact is still there, and nothing was added. Return the final text first, then two or three short lines on what changed.

## Detector scores

Never promise a score or call a text undetectable. Detectors change, disagree with each other, and also flag real people. See `references/test-results.md`.

## When to read a reference file

| File | Read it when |
| --- | --- |
| `references/my-voice.md` | It has been filled in by the user |
| `references/signs-of-ai.md` | Checking if a text sounds like AI, or a sentence still feels off |
| `references/stories.md` | Fiction and personal essays |
| `references/research-papers.md` | Anything with citations, statistics or study results |
| `references/plain-word-swaps.md` | You cannot run `scan` |
| `references/test-results.md` | Questions about detector scores |

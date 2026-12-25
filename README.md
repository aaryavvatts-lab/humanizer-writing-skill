# Humanizer Writing Skill

A free skill that makes writing simple, clear and natural. It takes out the usual signs of AI writing, like filler, stock phrases and neat little endings, and leaves plain text that is easy to follow.

It works in ChatGPT, Claude, Codex, Cursor, Gemini, GitHub Copilot, and any other AI tool that lets you paste in instructions.

Made by **Aaryav**.

## Example

**Before**

> I hope this email finds you well! I wanted to reach out regarding the robotics club budget. It is crucial that we prioritize purchasing two new motor kits, as our current equipment not only impacts our practice sessions but also jeopardizes our performance.

**After**

> I am writing about the robotics club budget. We need two new motor kits, because the ones we have are making practice harder and could hurt us at the competition.

## Set it up

### Chat apps, no install

Copy everything in [prompt.md](prompt.md) and paste it here:

| App | Where to paste it |
| --- | --- |
| ChatGPT | The start of a new chat, or the instructions of a project or custom GPT |
| Claude | The start of a new chat, or a project's instructions |
| Gemini | The start of a new chat, or the instructions of a Gem |
| Anything else | The start of a new chat, or wherever it takes custom instructions |

Then paste your text under it.

### Coding tools

```bash
git clone https://github.com/aaryavvatts-lab/humanizer-writing-skill.git
cd humanizer-writing-skill
```

| Tool | Command | Where it goes |
| --- | --- | --- |
| Claude Code | `./install.sh claude` | `~/.claude/skills` |
| Codex | `./install.sh codex` | `~/.agents/skills` and `~/.codex/skills` |
| Gemini CLI | `./install.sh gemini` | `~/.gemini/skills` |
| All three | `./install.sh all` | All of the above |
| Cursor | `./install.sh cursor path/to/project` | `.cursor/rules` in that project |
| GitHub Copilot | `./install.sh copilot path/to/project` | `.github/copilot-instructions.md` in that project |

If you already have a copy, the installer moves it to a backup folder first. On Windows, run it in Git Bash or WSL, or copy the folder yourself.

Then ask for it in plain words, like "humanize this email" or "make this essay sound like me".

## How it works

**Fix mode** is for your own rough words. It fixes grammar and swaps hard words, and it keeps your order, your opinions and your voice. This gives the best result.

**Rebuild mode** is for AI text. It pulls out the facts, drops the filler, and writes it again in plain language.

By default it writes at about a 10th-grade level, with no contractions, no parentheses and no em dashes. You can change any of that in `SKILL.md` or `prompt.md`. To make it sound like you, fill in [references/my-voice.md](references/my-voice.md).

## The checker script

`scripts/ai_marks.py` needs only Python 3.8 or newer and works offline.

```bash
# See what sounds off: stock phrases, fancy words, reading grade, choppy spots
python3 scripts/ai_marks.py scan draft.txt

# Remove hidden characters, straighten quotes, write out contractions
python3 scripts/ai_marks.py clean draft.txt -o clean.txt --quotes --full-forms
```

## What it does not do

It does not make AI text pass as human. In testing, 12 of 12 texts that started from a person's own words scored low on GPTZero, but only 3 of 22 rewritten AI texts did, and none of those was a full essay. The numbers are in [test-results.md](references/test-results.md).

So use it to clean up your own writing, or to make AI text easier to read. If your school or job has rules about AI, those rules still apply.

## What is inside

| File | What it is |
| --- | --- |
| `SKILL.md` | The full skill |
| `prompt.md` | The short version to paste into a chat |
| `references/` | Signs of AI with fixes, word swaps, stories, research papers, test results |
| `scripts/ai_marks.py` | The checker and cleaner |
| `install.sh` | The installer |

## Credits

The ideas for the signs of AI writing come from Wikipedia's [Signs of AI writing](https://en.wikipedia.org/wiki/Wikipedia:Signs_of_AI_writing) page and the studies and guides listed in [signs-of-ai.md](references/signs-of-ai.md). Two MIT-licensed projects shaped the workflow and the hidden-character cleaner: [humanizer](https://github.com/blader/humanizer) by Siqi Chen and [watermarks-remover](https://github.com/guillaumemeyer/watermarks-remover) by Guillaume Meyer.

## License

[MIT](LICENSE). Use it, change it, share it.

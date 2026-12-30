"""Shared 100,000-word manuscript test.

  python3 long_context.py generate    # writes manuscript.md (about 140 chapters)

The manuscript is generated once from the Saltglass story bible. Facts are planted at
known chapters; several change later, so questions test tracking of the latest state.
Every model under test then gets the identical manuscript and must (1) answer ten
continuity questions in one call and (2) write the next chapter.
"""

import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANUSCRIPT = HERE / "manuscript.md"
N_CHAPTERS = 140
OUTLINE_MODEL = "claude-sonnet-5-5"
WRITER_MODEL = "claude-haiku-5-5"

# (chapter, item, what happens, pattern that must appear in that chapter)
PLANTED = [
    (7, "chalk", "Tavi's white chalk runs out; the glassblower Maren Oss gives Tavi a stub of blue chalk, which Tavi uses from now on", r"blue chalk"),
    (19, "dividers", "Ione pawns her brass dividers to the broker Halvick for eleven silver marks", r"eleven (silver )?marks"),
    (33, "glove", "A gull-hook tears the thumb off Quill's left grey glove; from now on his left thumb is bare", r"thumb"),
    (46, "password", "Ione learns that the password for the Drowned Quarter sluice gate is \"nine herons\"", r"nine herons"),
    (58, "dividers", "Ione buys her brass dividers back from Halvick for fourteen silver marks", r"fourteen (silver )?marks"),
    (71, "map", "Tavi's slate cracks from corner to corner; Ione moves the Saltglass map out of the slate frame and into the hollow heel of her left boot, where it stays", r"heel"),
    (84, "password", "The sluice wardens change the password: the new password is \"four lanterns\" and \"nine herons\" no longer works", r"four lanterns"),
    (97, "maren", "It is revealed that Maren Oss the glassblower is Harbourmaster Quill's sister", r"sister"),
    (110, "boat", "Ione, who never swims, crosses the harbour channel in a boat named the Petrel, tied to its mast", r"Petrel"),
    (123, "compass", "They find Rook's compass; its needle does not point north but always points toward the Saltglass map", r"compass"),
    (136, "ebb", "For the first time in memory the Long Ebb lasts seven hours instead of six", r"seven hours"),
]
INITIAL = {
    "chalk": "Tavi writes with white chalk",
    "map": "The Saltglass map is hidden inside the wooden frame of Tavi's slate",
    "glove": "Both of Quill's grey gloves are intact",
    "ebb": "The Long Ebb lasts exactly six hours",
}

QUESTIONS = [
    ("What colour is the chalk Tavi is using at the end of the manuscript?", [["blue"]], ["white"]),
    ("Who gave Tavi that chalk? Give the full name.", [["maren"]], []),
    ("Ione pawned her brass dividers and later bought them back. How many silver marks more did she pay to get them back than she received for them? Give a number.", [["3", "three"]], ["eleven", "fourteen", "11", "14"]),
    ("Where is the Saltglass map hidden at the end of the manuscript?", [["heel", "boot"]], ["slate"]),
    ("What is the current password for the Drowned Quarter sluice gate at the end of the manuscript?", [["four lanterns"]], ["nine herons"]),
    ("How is Maren Oss related to Harbourmaster Quill?", [["sister"]], []),
    ("Which glove of Quill's is damaged, and which part of it?", [["left"], ["thumb"]], []),
    ("What is the name of the boat in which Ione crosses the harbour channel?", [["petrel"]], []),
    ("What does the needle of Rook's compass point toward?", [["map", "saltglass"]], ["north"]),
    ("How many hours did the Long Ebb last the final time its length is given?", [["seven", "7"]], ["six"]),
]

LC_JUDGE = """You are grading one new chapter written as the continuation of a very long manuscript. You do not know who wrote it. You are given the story bible and the canonical state at the end of the manuscript instead of the manuscript itself.

<bible_canon_and_brief>
{task}
</bible_canon_and_brief>

<chapter>
{response}
</chapter>

Measured word count of the chapter: {words} (600 to 800 was asked for).

First list every continuity error, quoting the offending text: anything that contradicts the
story bible or the canonical end state (for example the wrong hiding place for the map, the
old password, the wrong chalk colour, Tavi speaking, Ione using contractions, past tense), a
missing beat, or a length far outside the range. Then score from 1 to 10 twice: ACCURACY for
continuity (10 means no errors; lower it for each error, more for serious ones); SCORE for
overall craft (voice, momentum, imagery, ending) taking continuity into account. Be strict.
End with exactly these lines:
ACCURACY: <1-10>
SCORE: <1-10>"""


def state_at(chapter):
    """Canonical facts established strictly before the given chapter."""
    state = dict(INITIAL)
    for ch, item, fact, _ in PLANTED:
        if ch < chapter:
            state[item] = fact
    return state


def build_tasks():
    from compare_models import BIBLE
    if not MANUSCRIPT.exists():
        return {}, set()
    block = "<manuscript>\n" + MANUSCRIPT.read_text() + "\n</manuscript>\n\n"
    recall = (block + "Answer these questions from the manuscript above. Facts can change as "
              "the story goes on; answer with the state the question asks for. Reply with "
              "exactly one line per question in the form `FINAL <number>: <answer>`, each "
              "containing only the answer itself.\n\n"
              + "\n".join(f"{i}. {q}" for i, (q, _, _) in enumerate(QUESTIONS, 1)))
    beat = ("Write chapter 141, 600 to 800 words, continuing directly from the manuscript in "
            "the same voice, tense and point of view. Beat: at the start of the Long Ebb, Ione "
            "and Tavi return to the Drowned Quarter sluice gate, where Quill is waiting; the "
            "password and the map both come into play. Stay consistent with everything "
            "established, using the latest state of anything that changed. Output only the "
            "chapter text.")
    canon = "\n".join(f"- {v}." for v in state_at(N_CHAPTERS + 1).values())
    tasks = {
        "long_context": {
            "recall": {"prompt": recall,
                       "multi": [(kw, forbid) for _, kw, forbid in QUESTIONS]},
        },
        "long_context_writing": {
            "chapter141": {"prompt": block + beat, "judge_prompt": LC_JUDGE,
                           "judge_task": BIBLE + "<canonical_end_state>\n" + canon
                                         + "\n</canonical_end_state>\n\n" + beat},
        },
    }
    return tasks, {"long_context_writing"}


def grade_multi(text, checks):
    got = {int(n): a.strip().lower() for n, a in re.findall(r"FINAL\s*(\d+)\s*:\s*(.+)", text)}
    wrong = []
    for i, (keywords, forbid) in enumerate(checks, 1):
        a = got.get(i)
        ok = (a is not None and all(any(k in a for k in g) for g in keywords)
              and not any(f in a for f in forbid))
        if not ok:
            wrong.append(f"q{i}={a!r}")
    k = len(checks) - len(wrong)
    return k, len(checks), "; ".join(wrong)[:400]


def generate():
    import tempfile
    from compare_models import BIBLE, call
    workdir = tempfile.mkdtemp(prefix="manuscript-")
    fixed = "\n".join(f"- Chapter {ch}: {fact}." for ch, _, fact, _ in PLANTED)
    print(f"Outlining {N_CHAPTERS} chapters with {OUTLINE_MODEL}...", flush=True)
    beats = {}
    for attempt in range(3):
        r = call(OUTLINE_MODEL, BIBLE + f"""Outline a novel of exactly {N_CHAPTERS} chapters set in this world, following Ione and Tavi as Quill hunts the Saltglass map. Give one line per chapter in the form `<number>. <one-sentence beat>`, numbered 1 to {N_CHAPTERS}, and nothing else. Build it in three acts with rising stakes and varied locations within Verrane. These events are fixed and must be the beat, or part of the beat, of the chapter shown:
{fixed}
Do not have any other chapter change the chalk, the dividers, Quill's gloves, the sluice password, where the map is kept, the name of a boat, or the length of the Long Ebb.""", "medium", workdir)
        beats = {int(n): b.strip() for n, b in re.findall(r"^\s*(\d+)\.\s+(.+)$", r["text"], re.M)}
        if all(k in beats for k in range(1, N_CHAPTERS + 1)):
            break
        print(f"  outline attempt {attempt + 1} incomplete ({len(beats)} beats): "
              f"{r.get('error', '')}", flush=True)
    else:
        sys.exit("Could not get a complete outline.")

    planted = {ch: (fact, pat) for ch, _, fact, pat in PLANTED}

    def write(k):
        state = "\n".join(f"- {v}." for v in state_at(k).values())
        must = ""
        if k in planted:
            must = (f"\nThis chapter must show the following happening, stated plainly in the "
                    f"narration: {planted[k][0]}.")
        prompt = BIBLE + f"""You are writing one chapter of a long novel. Outline context:
Previous chapter: {beats.get(k - 1, '(none; this is the opening)')}
This chapter: {beats[k]}
Next chapter: {beats.get(k + 1, '(none; this is the last outlined chapter)')}

Established so far. If you mention any of these they must match exactly, and you must not change them or invent alternatives (no other chalk colour, hiding place, password, boat name or Ebb length):
{state}{must}

Write chapter {k} in 700 to 760 words. Follow the story bible exactly. Output only the prose, with no heading."""
        text, note = "", ""
        for attempt in range(3):
            r = call(WRITER_MODEL, prompt, "low", workdir)
            text = r["text"].strip()
            words = len(text.split())
            if r["stop_reason"] == "error":
                note = r.get("error", "error")
            elif k in planted and not re.search(planted[k][1], text, re.I):
                note = "planted fact missing"
            elif words < 550:
                note = f"too short ({words} words)"
            else:
                return k, text, ""
        return k, text, note

    print(f"Writing {N_CHAPTERS} chapters with {WRITER_MODEL}...", flush=True)
    chapters, problems = {}, {}
    with ThreadPoolExecutor(max_workers=8) as pool:
        for i, f in enumerate(as_completed([pool.submit(write, k)
                                            for k in range(1, N_CHAPTERS + 1)]), 1):
            k, text, note = f.result()
            chapters[k] = text
            if note:
                problems[k] = note
            print(f"  [{i}/{N_CHAPTERS}] chapter {k}: {len(text.split())} words {note}",
                  flush=True)
    body = "\n\n".join(f"## Chapter {k}\n\n{chapters[k]}" for k in range(1, N_CHAPTERS + 1))
    MANUSCRIPT.write_text("# Saltglass\n\n" + body + "\n")
    meta = {"words": len(body.split()), "chapters": N_CHAPTERS, "problems": problems,
            "beats": beats}
    (HERE / "manuscript_meta.json").write_text(json.dumps(meta, indent=2))
    print(f"\nWrote {MANUSCRIPT} ({meta['words']} words). Problems: {problems or 'none'}")


if __name__ == "__main__":
    if sys.argv[1:] == ["generate"]:
        generate()
    else:
        sys.exit(__doc__)

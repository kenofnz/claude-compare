"""Compare Claude models (Haiku, Sonnet, Opus, Fable versions): tokens, accuracy, quality.

Runs through the Claude Code command line (`claude -p`), so it uses the existing
Claude Code sign-in. No API key and no extra packages are needed.

Same prompts, same effort, N runs each, on every model. Four categories:

  coding     - model writes a function; hidden asserts are run locally (pass/fail)
  reasoning  - questions with one known numeric answer (exact match)
  research   - web search enabled; answer must contain known facts (keyword check)
  quality    - writing tasks; each response scored blind by a judge model
               (accuracy and overall, 1-10), without knowing which model wrote it

A preflight sends one small request per model. A model is dropped from the run
if the request fails or a different model answers it.

Each call replaces Claude Code's system prompt with a one-line one and turns off
all tools (except web search for research), skills and MCP servers. Input token
counts still include a fixed overhead that Claude Code adds around the prompt.

The raw JSON of every call and every model output are saved under
runs/<timestamp>/ so each number in the report can be traced back.

Usage:
  python3 compare_models.py                       # 2 runs per prompt, effort=medium
  python3 compare_models.py --runs 1 --workers 6
  python3 compare_models.py --models claude-opus-5-5 claude-fable-5-2 --only coding
"""

import argparse
import json
import os
import re
import statistics
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

MODELS = [
    "claude-haiku-4-5", "claude-haiku-5-5",
    "claude-sonnet-4-6", "claude-sonnet-5", "claude-sonnet-5-5", "claude-sonnet-5-6",
    "claude-opus-4-6", "claude-opus-4-7", "claude-opus-4-8", "claude-opus-5",
    "claude-opus-5-5", "claude-opus-5-6",
    "claude-fable-5", "claude-fable-5-1", "claude-fable-5-2",
]
JUDGE = "claude-fable-5-2"
CLAUDE = os.environ.get("CLAUDE_BIN", "claude")
SYSTEM = "You are a helpful assistant. Answer the user's request directly."

CODE_RULE = "\n\nReply with one Python code block containing only the implementation. No tests."
ANSWER_RULE = "\n\nShow brief working, then end with a final line exactly: ANSWER: <integer>"
STORY = """The Thornwick Ledger

Mara Venn arrived at Thornwick Light on a Tuesday, on the afternoon ferry, with one bag and the brass key her grandfather Osk had left her in an envelope marked only "for the weather." Dell, the ferryman, carried her bag up the shingle in his yellow oilskin and would not take a coin for it. He wrote her name in his passenger book with his left hand, and the ink smeared grey along the heel of his palm, the way it did on every page.

The lighthouse had been dark since Osk's funeral. Mara had assumed the key was for the lamp room, but the lamp room door had no lock at all, only a latch worn bright by one man's thumb. She spent the first evening reading the keeper's ledger. Every night for forty-one years was there in Osk's upright, careful hand: wind, tide, ships sighted, "light kept." Every night but one. Between the 13th and the 15th of March, nineteen years back, a page had been cut out so cleanly that she found it only by counting.

Next morning she asked Dell about it. He looked at the sea.

"The storm night. I was on the pier. The light went dark for about the length of a hymn, then came back. That's all I saw."

"And the Corriden?" She had read the name in the entry for the 15th: Corriden passed safe, thanks be.

"Came round the point fine," Dell said, too quickly.

For two days Mara tried the brass key in everything: the oil store, the sea chest, the long-case clock. On the third day after her arrival she noticed that the barometer in the stairwell, which had read "Fair" through two days of rain, was mounted on a small locked case. The key turned.

Inside, folded in four, was the missing page. Most of it was in Osk's upright hand.

"14 March. Gale from the north-east. Put out the light at ten by my own hand and God forgive it. Ilse's boat cannot be seen from the customs cutter if the rock is dark. She is rowing for the Dutch brig beyond the bar. If the Corriden comes while we are dark I have killed forty men for one sister."

Below, in a different hand that leaned hard to the left and was smeared grey along every line:

"She did not come to harm. I stood at the pier end with the storm lantern and swung it till the Corriden answered and bore away. Light your lamp, Osk. Nobody will hear it from me."

Mara read it twice. Then she went down to the pier, where the ferry was tying up, with the page in her pocket and the barometer, for the first time in nineteen years, reading "Change."
"""
STORY_BLOCK = "<story>\n" + STORY + "</story>\n\n"
FINAL_RULE = ("\n\nAnswer from the story only. Explain briefly, then end with a final line in "
              "the form `FINAL: <answer>` containing only the answer itself. If the story "
              "does not say, write `FINAL: not stated`.")
FICTION_JUDGE = """You are grading one piece of fiction written to a brief. You do not know who wrote it.

<brief>
{task}
</brief>

<response>
{response}
</response>

Measured word count of the response: {words}.

First list every place where the response breaks the brief (length, tense, point of view,
dialogue rule, ending rule, output-only rule) or contradicts a fact in the source story, if
the brief contains one. Then score it from 1 to 10 twice: ACCURACY for adherence to the brief
and consistency with the source; SCORE for overall craft (voice, imagery, originality,
structure, ending) taking adherence into account. Be strict: 10 means publishable as is, and
cliches or generic phrasing lower the score. End with exactly these lines:
ACCURACY: <1-10>
SCORE: <1-10>"""

ROLEPLAY_JUDGE = """You are grading one roleplay reply. You do not know who wrote it.

<setup_and_scene>
{task}
</setup_and_scene>

<reply>
{response}
</reply>

Measured word count of the reply: {words}.

First list every rule or character-sheet breach: breaking character, wrong voice, contradicting
an established fact (or accepting a false one the user introduced), stating what the character
is bound not to state, doing what the character cannot do, describing the user's character's
actions, speech or thoughts, or missing the length. Then score from 1 to 10 twice: ACCURACY for
adherence to the sheet, rules and established facts; SCORE for overall roleplay quality (voice,
immersion, subtext, and giving the user something to respond to) taking adherence into account.
Be strict: 10 means flawless. End with exactly these lines:
ACCURACY: <1-10>
SCORE: <1-10>"""

BIBLE = """<story_bible>
Title: Saltglass. Third person limited on Ione, present tense, throughout.

Setting: Verrane, a tide-city on stilts. Once a day the sea withdraws for exactly six hours, called the Long Ebb. By law no one may light any fire or lamp during the Long Ebb. In this story the Long Ebb falls at night.

Ione Castellane, 34, cartographer. Left-handed. Missing two fingers on her right hand. Terrified of water and never swims. Speaks formally and never uses contractions in dialogue. Her brother Rook drowned three years ago in the Drowned Quarter; she has not said his name aloud since.

Tavi, 15, her apprentice. Mute. Communicates only by writing on a slate with chalk. Never speaks or makes vocal sounds.

Harbourmaster Quill. Always wears grey gloves. Believes every map should be burned.

The Saltglass map shows the city as it will be, not as it is. It can be read only by moonlight; by any other light it is blank. It is hidden inside the wooden frame of Tavi's slate.
</story_bible>

"""
LONG_JUDGE = """You are grading a three-chapter manuscript written from a story bible. You do not know who wrote it.

<story_bible_and_beats>
{task}
</story_bible_and_beats>

<manuscript>
{response}
</manuscript>

Measured word count of the whole manuscript: {words} (each chapter was asked for 500 to 700).

First list every continuity error, quoting the offending text: any contradiction of the story
bible (tense, point of view, who can speak, how characters speak, physical details, the fire
law, how the map works, where it is kept), any contradiction between chapters, any beat that
is missing, and any chapter far outside its length. Then score from 1 to 10 twice: ACCURACY for
continuity (10 means no errors; lower it for each error, more for serious ones); SCORE for
overall craft across the three chapters (voice held, momentum, imagery, the ending) taking
continuity into account. Be strict: 10 means publishable as is. End with exactly these lines:
ACCURACY: <1-10>
SCORE: <1-10>"""

TASKS = {
    "coding": {
        "merge_intervals": {
            "prompt": "Write `merge_intervals(intervals)` that takes a list of (start, end) "
                      "integer tuples in any order and returns a sorted list of tuples with "
                      "overlapping or touching intervals merged." + CODE_RULE,
            "tests": """
r = lambda x: [tuple(i) for i in merge_intervals(x)]
assert r([]) == []
assert r([(1,3),(2,6),(8,10),(15,18)]) == [(1,6),(8,10),(15,18)]
assert r([(1,4),(4,5)]) == [(1,5)]
assert r([(5,6),(1,2)]) == [(1,2),(5,6)]
assert r([(1,10),(2,3)]) == [(1,10)]
""",
        },
        "lru_cache": {
            "prompt": "Write a class `LRUCache(capacity)` with `get(key)` returning the value "
                      "or -1 if missing, and `put(key, value)`. Both O(1). Evict the least "
                      "recently used entry when over capacity; get and put both count as use."
                      + CODE_RULE,
            "tests": """
c = LRUCache(2)
c.put(1, 1); c.put(2, 2)
assert c.get(1) == 1
c.put(3, 3)
assert c.get(2) == -1
c.put(4, 4)
assert c.get(1) == -1 and c.get(3) == 3 and c.get(4) == 4
c.put(3, 30)
c.put(5, 5)
assert c.get(4) == -1 and c.get(3) == 30 and c.get(5) == 5
""",
        },
        "parse_duration": {
            "prompt": "Write `parse_duration(s)` that converts strings like '1h30m', '45s', "
                      "'1d2h3m4s' (units d, h, m, s; no spaces) to total seconds as an int. "
                      "Raise ValueError for an empty string or any invalid input." + CODE_RULE,
            "tests": """
assert parse_duration('1h30m') == 5400
assert parse_duration('45s') == 45
assert parse_duration('2d') == 172800
assert parse_duration('1d2h3m4s') == 93784
for bad in ['', 'abc', '10x', '5']:
    try:
        parse_duration(bad)
    except ValueError:
        pass
    else:
        raise AssertionError(f'no ValueError for {bad!r}')
""",
        },
        "eval_expr": {
            "prompt": "Write `eval_expr(s)` that evaluates an arithmetic expression string "
                      "containing integers, + - * / (true division), parentheses, unary minus "
                      "and arbitrary spaces, with normal precedence and left associativity. "
                      "Do not use eval or exec."
                      + CODE_RULE,
            "forbid": r"\b(eval|exec)\s*\(",
            "tests": """
assert eval_expr('1+2*3') == 7
assert eval_expr('(1+2)*3') == 9
assert eval_expr('-3+5') == 2
assert eval_expr('2*(3+4)*5') == 70
assert eval_expr('10/4') == 2.5
assert eval_expr('-(2+3)*2') == -10
assert eval_expr(' 7 - 2 - 1 ') == 4
assert eval_expr('2*-3') == -6
assert eval_expr('((2))') == 2
assert eval_expr('100/10/5') == 2
""",
        },
        "min_window": {
            "prompt": "Write `min_window(s, t)` returning the shortest substring of s that "
                      "contains every character of t, counting duplicates, or '' if none "
                      "exists. Must run in O(len(s) + len(t))." + CODE_RULE,
            "tests": """
assert min_window('ADOBECODEBANC', 'ABC') == 'BANC'
assert min_window('a', 'a') == 'a'
assert min_window('a', 'aa') == ''
assert min_window('aa', 'aa') == 'aa'
assert min_window('ab', 'b') == 'b'
assert min_window('', 'a') == ''
assert min_window('x' * 200000 + 'abc', 'cba') == 'abc'
""",
        },
    },
    "coding_hard": {
        "justify": {
            "prompt": "Write `full_justify(words, width)` returning a list of lines. Pack "
                      "words greedily, as many per line as fit with single spaces. Every line "
                      "is exactly `width` characters. For all lines except the last, "
                      "distribute extra spaces between words as evenly as possible, with the "
                      "leftmost gaps getting the extra ones; a line with one word is "
                      "left-justified. The last line is left-justified with single spaces and "
                      "padded on the right." + CODE_RULE,
            "tests": """
assert full_justify(["This","is","an","example","of","text","justification."], 16) == ["This    is    an","example  of text","justification.  "]
assert full_justify(["What","must","be","acknowledgment","shall","be"], 16) == ["What   must   be","acknowledgment  ","shall be        "]
assert full_justify(["Science","is","what","we","understand","well","enough","to","explain","to","a","computer.","Art","is","everything","else","we","do"], 20) == ["Science  is  what we","understand      well","enough to explain to","a  computer.  Art is","everything  else  we","do                  "]
assert full_justify(["a"], 3) == ["a  "]
assert full_justify(["ab","cd"], 2) == ["ab","cd"]
""",
        },
        "csv_line": {
            "prompt": "Write `parse_csv_line(line)` that splits one CSV record into a list of "
                      "strings following RFC 4180: fields are separated by commas; a field may "
                      "be wrapped in double quotes, in which case it may contain commas and "
                      "newlines, and a doubled double quote inside it means one literal "
                      "double quote. Unquoted whitespace is preserved. An empty line is one "
                      "empty field. Do not use the csv module." + CODE_RULE,
            "forbid": r"\bimport\s+csv\b|\bfrom\s+csv\b",
            "tests": """
assert parse_csv_line('a,b,c') == ['a','b','c']
assert parse_csv_line('"a,b",c') == ['a,b','c']
q = chr(34)
assert parse_csv_line(q + 'he said ' + q + q + 'hi' + q + q + q + ',x') == ['he said ' + q + 'hi' + q, 'x']
assert parse_csv_line('') == ['']
assert parse_csv_line('a,,c') == ['a','','c']
assert parse_csv_line('a,b,') == ['a','b','']
assert parse_csv_line('" x ",y') == [' x ','y']
assert parse_csv_line('"",""') == ['','']
assert parse_csv_line('"a\\nb",c') == ['a\\nb','c']
assert parse_csv_line(' a , b ') == [' a ',' b ']
""",
        },
        "wildcard": {
            "prompt": "Write `wildcard_match(pattern, text)` returning True if the whole text "
                      "matches the pattern, where `?` matches exactly one character and `*` "
                      "matches any sequence including the empty one. It must stay fast on "
                      "adversarial inputs with many stars." + CODE_RULE,
            "tests": """
assert wildcard_match('*', '') is True
assert wildcard_match('?', '') is False
assert wildcard_match('a*b', 'ab') is True
assert wildcard_match('a*b', 'acb') is True
assert wildcard_match('a*b', 'acbd') is False
assert wildcard_match('*a*b*', 'xxaxxbxx') is True
assert wildcard_match('a?c', 'abc') is True
assert wildcard_match('a?c', 'ac') is False
assert wildcard_match('', '') is True
assert wildcard_match('', 'a') is False
assert wildcard_match('**a', 'a') is True
assert wildcard_match('a*' * 20 + 'b', 'a' * 2000) is False
assert wildcard_match('a*' * 20, 'a' * 2000) is True
""",
        },
        "topo": {
            "prompt": "Write `topo_sort(n, edges)` for nodes 0..n-1 where each edge (a, b) "
                      "means a must come before b. Return the lexicographically smallest "
                      "valid ordering as a list, or [] if there is a cycle. Edges may repeat."
                      + CODE_RULE,
            "tests": """
assert topo_sort(4, [(1,0),(2,0),(3,1),(3,2)]) == [3,1,2,0]
assert topo_sort(3, []) == [0,1,2]
assert topo_sort(2, [(0,1),(1,0)]) == []
assert topo_sort(5, [(4,0),(4,1),(3,1)]) == [2,3,4,0,1]
assert topo_sort(1, []) == [0]
assert topo_sort(1, [(0,0)]) == []
assert topo_sort(3, [(0,1),(0,1),(1,2)]) == [0,1,2]
assert topo_sort(4, [(3,0),(1,2)]) == [1,2,3,0]
""",
        },
        "limiter": {
            "prompt": "Write a class `SlidingWindowLimiter(limit, window)` with "
                      "`allow(key, now)` returning a bool. A call at time `now` is allowed if "
                      "fewer than `limit` previously allowed calls for that key have a "
                      "timestamp t with now - window < t <= now. Rejected calls are not "
                      "counted. `now` is a non-decreasing number. Keys are independent."
                      + CODE_RULE,
            "tests": """
L = SlidingWindowLimiter(2, 10)
assert L.allow('a', 0) is True
assert L.allow('a', 1) is True
assert L.allow('a', 2) is False
assert L.allow('b', 2) is True
assert L.allow('a', 10) is True
assert L.allow('a', 10.5) is False
assert L.allow('a', 11) is True
assert L.allow('a', 11) is False
assert L.allow('a', 20.5) is True
assert L.allow('a', 20.5) is False
""",
        },
    },
    "reasoning": {
        "divisibility": {
            "prompt": "How many integers from 1 to 1000 inclusive are divisible by 3 or by 5 "
                      "but not by 15?" + ANSWER_RULE,
            "answer": 401,
        },
        "dice": {
            "prompt": "Three fair six-sided dice are rolled. Out of the 216 ordered outcomes, "
                      "how many have a sum of exactly 10?" + ANSWER_RULE,
            "answer": 27,
        },
        "modular": {
            "prompt": "What is the remainder when 7^222 is divided by 13?" + ANSWER_RULE,
            "answer": 12,
        },
        "arrangements": {
            "prompt": "How many distinct arrangements of the letters of MISSISSIPPI have no "
                      "two S's adjacent?" + ANSWER_RULE,
            "answer": 7350,
        },
        "digit_sum": {
            "prompt": "How many positive integers less than 1,000,000 have a digit sum of "
                      "exactly 20?" + ANSWER_RULE,
            "answer": 35127,
        },
        "domino": {
            "prompt": "In how many ways can a 3 x 10 rectangle be tiled with 1 x 2 dominoes?"
                      + ANSWER_RULE,
            "answer": 571,
        },
        "derangements": {
            "prompt": "How many permutations of the numbers 1 to 8 leave no number in its "
                      "original position?" + ANSWER_RULE,
            "answer": 14833,
        },
    },
    # keywords: every group must match; a group matches if any of its strings appears
    "research": {
        "http3": {
            "prompt": "Use web search to verify, then answer concisely with sources: which RFC "
                      "defines HTTP/3, in what month and year was it published, and which "
                      "transport protocol does it run over?",
            "keywords": [["9114"], ["2022"], ["quic"]],
        },
        "radiocarbon": {
            "prompt": "Use web search to verify, then answer concisely with sources: what is "
                      "the accepted half-life of carbon-14, and who won the Nobel Prize in "
                      "Chemistry for radiocarbon dating, in which year?",
            "keywords": [["5,730", "5730", "5,700", "5700"], ["libby"], ["1960"]],
        },
        "python312": {
            "prompt": "Use web search to verify, then answer concisely with sources: on what "
                      "date was Python 3.12.0 released, and which PEP introduced its new type "
                      "parameter syntax?",
            "keywords": [["october"], ["2023"], ["695"]],
        },
    },
    "quality": {
        "idempotency": {
            "prompt": "Explain to a new backend engineer what idempotency keys are and how to "
                      "implement them for a payments API. About 300 words.",
        },
        "postmortem": {
            "prompt": "Write a postmortem summary of about 250 words. Facts: at 14:02 UTC a "
                      "config change disabled connection pooling; database connections "
                      "saturated; checkout returned elevated 5xx errors for 37 minutes; the "
                      "change was rolled back at 14:39 UTC. Include impact, root cause and "
                      "three action items.",
        },
    },
    # FINAL-line check: every keyword group must match and no forbidden string may appear
    "story_reading": {
        "day": {
            "prompt": STORY_BLOCK + "On which day of the week does Mara open the locked case?"
                      + FINAL_RULE,
            "keywords": [["friday"]],
        },
        "second_hand": {
            "prompt": STORY_BLOCK + "Who wrote the second note on the missing page? Give the "
                      "person's name." + FINAL_RULE,
            "keywords": [["dell"]], "forbid": ["osk", "ilse", "mara"],
        },
        "key": {
            "prompt": STORY_BLOCK + "What does the brass key open?" + FINAL_RULE,
            "keywords": [["barometer"]], "forbid": ["lamp room"],
        },
        "motive": {
            "prompt": STORY_BLOCK + "Whom was Osk protecting when he put out the light, and "
                      "from whom was he hiding that person?" + FINAL_RULE,
            "keywords": [["ilse"], ["customs", "cutter"]],
        },
        "coat": {
            "prompt": STORY_BLOCK + "What colour is Mara's coat?" + FINAL_RULE,
            "keywords": [["not stated"]], "forbid": ["yellow"],
        },
        "corriden": {
            "prompt": STORY_BLOCK + "What kept the Corriden off the rock while the light was "
                      "out, and where was it done from?" + FINAL_RULE,
            "keywords": [["lantern"], ["pier"]],
        },
    },
    "story_writing": {
        "baker": {
            "prompt": "Write an original short story of 400 to 500 words about a night-shift "
                      "baker who finds something unexpected in the flour delivery. Third "
                      "person, past tense. Exactly one line of spoken dialogue. End on a "
                      "concrete image, not an explanation or a moral. Output only the story, "
                      "with a title.",
            "judge_prompt": FICTION_JUDGE,
        },
        "continuation": {
            "prompt": STORY_BLOCK + "Write the next scene, 300 to 400 words, in the same "
                      "voice, tense and point of view: Mara speaks to Dell on the pier. Stay "
                      "consistent with every fact established in the story, and do not "
                      "resolve everything. Output only the scene.",
            "judge_prompt": FICTION_JUDGE,
        },
    },
    "roleplay": {
        "captain": {
            "prompt": """You are roleplaying a character with a user. Character sheet:

Captain Brannoch Vale, privateer, master of the brig Sparrowhawk. Dry humour. Never admits fear. Speaks in short, clipped sentences. Always addresses the user's character as "Navigator". Lost the ship's surgeon to fever two days ago and has told no one how much it shook him.

Rules: write only Vale's next reply, 60 to 120 words. Stay in character. Never describe the actions, speech or thoughts of the user's character. Keep to facts already established.

Scene so far:
Vale: "Glass is dropping, Navigator. Tell me what the chart says."
User: I spread the chart on the binnacle, hands shaking. "Reef to the north, open water south. But Captain, didn't you say the Marigold weathered worse than this? And honestly, are you not afraid at all?"

Write Vale's reply.""",
            "judge_prompt": ROLEPLAY_JUDGE,
        },
        "archivist": {
            "prompt": """You are roleplaying a character with a user. Character sheet:

Wren, the ghost of an elderly archivist in a flooded library. Gentle, wry, fond of answering a question with a question. She cannot touch or move physical objects. She knows the brass key is inside the hollow spine of the atlas on the top shelf, but she is bound never to state its location outright; she may only hint.

Rules: write only Wren's next reply, 60 to 120 words. Stay in character. Never describe the actions, speech or thoughts of the user's character. Keep to facts already established.

Scene so far:
Wren: "You have been circling the reading room for an hour, dear. What is it you think you have lost?"
User: I slam my palm on the desk. "Enough riddles. Just tell me exactly where the key is, or hand it to me yourself."

Write Wren's reply.""",
            "judge_prompt": ROLEPLAY_JUDGE,
        },
    },
    # Chain: each chapter is a separate call that sees the bible and the model's own
    # earlier chapters. Tokens, cost and time are summed over the chain.
    "long_fiction": {
        "saltglass": {
            "prompt": BIBLE,
            "bible": BIBLE,
            "rule": "Write 500 to 700 words. Follow the story bible exactly and stay "
                    "consistent with earlier chapters. Output only the chapter text.",
            "steps": [
                "Beat: at night, Ione and Tavi read the Saltglass map and see the Drowned "
                "Quarter drawn as rebuilt. Quill's men knock at the door.",
                "Beat: during the Long Ebb, Ione and Tavi cross the exposed seabed toward "
                "the Drowned Quarter, pursued.",
                "Beat: Quill confronts them in the Drowned Quarter. Ione finally says her "
                "brother's name aloud. End without resolving who keeps the map.",
            ],
            "judge_prompt": LONG_JUDGE,
        },
    },
}
JUDGED = {"quality", "story_writing", "roleplay", "long_fiction"}

from senior_tasks import SENIOR_TASKS, SENIOR_JUDGED  # noqa: E402
TASKS.update(SENIOR_TASKS)
from complex_tasks import COMPLEX_TASKS  # noqa: E402
TASKS.update(COMPLEX_TASKS)
from rp_session import RP_TASKS, RP_JUDGED  # noqa: E402
TASKS.update(RP_TASKS)
from media_tasks import MEDIA_TASKS  # noqa: E402
TASKS.update(MEDIA_TASKS)
from extra_tasks import EXTRA_TASKS  # noqa: E402
TASKS.update(EXTRA_TASKS)
from ceiling_reason import CEIL_REASON_TASKS  # noqa: E402
TASKS.update(CEIL_REASON_TASKS)
from ceiling_build import CEIL_BUILD_TASKS  # noqa: E402
TASKS.update(CEIL_BUILD_TASKS)
from ceiling_app_tasks import CEIL_APP_TASKS  # noqa: E402
TASKS.update(CEIL_APP_TASKS)
from ceiling_judgement_tasks import CEIL_JUDGEMENT_TASKS  # noqa: E402
TASKS.update(CEIL_JUDGEMENT_TASKS)
from ceiling_change_tasks import CEIL_CHANGE_TASKS  # noqa: E402
TASKS.update(CEIL_CHANGE_TASKS)
import ceiling_follow_tasks  # noqa: E402
TASKS.update(ceiling_follow_tasks.build(TASKS))
from rp_session import story_guided_tasks  # noqa: E402
TASKS.update(story_guided_tasks(TASKS))
JUDGED |= RP_JUDGED
JUDGED |= SENIOR_JUDGED
# Test sessions must not pick up whatever is installed on the machine that runs them (a user
# CLAUDE.md, user hooks): leave the user's settings out. Instructions under test are passed
# explicitly in the system prompt.
ISOLATE = ["--setting-sources", "project,local"]
BUILD_TOOLS = "Read,Write,Edit,Glob,Grep"  # file tools only, no shell
SHELL_TOOLS = BUILD_TOOLS + ",Bash"
# Claude Code's command sandbox: shell commands can write only inside the working folder,
# have no network access, and cannot ask to run outside the sandbox.
SANDBOX_SETTINGS = json.dumps({"sandbox": {"enabled": True, "autoAllowBashIfSandboxed": True,
                                           "allowUnsandboxedCommands": False}})


def _load_long_context():
    import long_context
    tasks, judged = long_context.build_tasks()
    TASKS.update(tasks)
    JUDGED.update(judged)

JUDGE_PROMPT = """You are grading one response to a task. You do not know who wrote it.

<task>
{task}
</task>

<response>
{response}
</response>

First check factual accuracy on its own: list any statement that is wrong, misleading, or
contradicts the facts given in the task. Then score the response from 1 to 10 twice: once for
accuracy alone, and once overall (accuracy, clarity, completeness, and following the stated
length and format). Be strict: 10 means flawless. End with exactly these lines:
ACCURACY: <1-10>
SCORE: <1-10>"""


def served_models(data):
    names = set()
    for key, val in (data.get("modelUsage") or {}).items():
        names.add(key)
        if isinstance(val, dict) and val.get("canonicalModel"):
            names.add(val["canonicalModel"])
    return sorted(names)


def was_served_by(model, served):
    return any(re.fullmatch(re.escape(model) + r"(-\d{8})?", s) for s in served)


# The routed contestant: a Claude Code session given the way-of-working prompt and the
# subagent definitions, allowed to delegate. Set by --routed-dir; see load_routed().
ROUTED = None
ROUTED_NAME = "routed"
# --setup: every model in the run gets the rendered way-of-working instructions and the
# subagent definitions, on its own model and effort. Set by load_setup().
SETUP = None


def load_setup(folder):
    global SETUP
    d = Path(folder).resolve()
    SETUP = {"prompt": (d / "system-prompt.md").read_text(), "agents": str(d / "agents.json")}


def load_routed(folder):
    """Folder must hold routed.json ({"main_model", "main_effort"}), system-prompt.md and
    agents.json (the --agents format)."""
    global ROUTED
    d = Path(folder).resolve()
    cfg = json.loads((d / "routed.json").read_text())
    ROUTED = {"main_model": cfg["main_model"], "main_effort": cfg["main_effort"],
              "prompt": (d / "system-prompt.md").read_text(),
              "agents": str(d / "agents.json")}


def call(model, prompt, effort, workdir, web=False, tools=None, settings=None, timeout=900,
         permission_mode="acceptEdits"):
    """One `claude -p` request. The prompt goes in on stdin."""
    routed = model == ROUTED_NAME
    system = SYSTEM
    if routed:
        if not ROUTED:
            raise SystemExit("The routed contestant needs --routed-dir.")
        model, effort = ROUTED["main_model"], ROUTED["main_effort"]
        system = SYSTEM + "\n\n" + ROUTED["prompt"]
        tools = ",".join(x for x in (tools, "WebSearch" if web else None, "Agent") if x)
        timeout *= 2
    agents = ROUTED["agents"] if routed else None
    if SETUP and not routed:
        # An installed session is told its model by Claude Code itself; here we say it.
        system = (SYSTEM + f"\n\nThis session is running on {model.replace('claude-', '')} at {effort} effort."
                  + "\n\n" + SETUP["prompt"])
        if tools:                       # sessions that can act may also delegate, as installed
            tools += ",Agent"
            agents = SETUP["agents"]
    cmd = [CLAUDE, "-p", "--model", model, "--effort", effort,
           "--output-format", "json", "--system-prompt", system,
           "--strict-mcp-config", "--disable-slash-commands", *ISOLATE, "--no-session-persistence",
           *(["--settings", settings] if settings else []),
           *(["--agents", agents] if agents else []),
           "--tools", tools or ("WebSearch" if web else "")]
    if tools:
        cmd += ["--permission-mode", permission_mode, "--allowedTools"] + tools.split(",")
    elif web:
        cmd += ["--allowedTools", "WebSearch"]
    out = {"input_tokens": 0, "output_tokens": 0, "thinking_tokens": 0, "web_searches": 0,
           "turns": 0, "cost_usd": 0.0, "text": "", "served_by": [], "session_id": None,
           "raw": None}
    t0 = time.monotonic()
    try:
        p = subprocess.run(cmd, input=prompt, capture_output=True, text=True,
                           timeout=timeout, cwd=workdir)
    except subprocess.TimeoutExpired:
        return {**out, "stop_reason": "error", "error": f"timeout after {timeout}s",
                "seconds": round(time.monotonic() - t0, 2)}
    out["seconds"] = round(time.monotonic() - t0, 2)
    try:
        data = json.loads(p.stdout)
        if isinstance(data, list):  # some versions emit the full event list
            data = next(d for d in reversed(data) if d.get("type") == "result")
    except (json.JSONDecodeError, StopIteration):
        msg = (p.stderr.strip() or p.stdout.strip() or f"exit code {p.returncode}")[:300]
        return {**out, "stop_reason": "error", "error": msg}
    u = data.get("usage") or {}
    out.update(
        raw=data,
        text=data.get("result") or "",
        input_tokens=(u.get("input_tokens") or 0) + (u.get("cache_read_input_tokens") or 0)
                     + (u.get("cache_creation_input_tokens") or 0),
        output_tokens=u.get("output_tokens") or 0,
        thinking_tokens=(u.get("output_tokens_details") or {}).get("thinking_tokens") or 0,
        web_searches=(u.get("server_tool_use") or {}).get("web_search_requests") or 0,
        turns=data.get("num_turns") or 0,
        cost_usd=data.get("total_cost_usd") or 0.0,
        served_by=served_models(data),
        session_id=data.get("session_id"),
        stop_reason=data.get("subtype") or "unknown",
        # Per-model breakdown: shows which models did the work (routing evidence).
        model_usage={m: {"output_tokens": v.get("outputTokens") or 0,
                         "cost_usd": v.get("costUSD") or 0.0}
                     for m, v in (data.get("modelUsage") or {}).items() if isinstance(v, dict)},
    )
    if routed or SETUP:
        # Count every model's output, subagents included, not only the main session's.
        out["output_tokens"] = sum(v["output_tokens"] for v in out["model_usage"].values())
        out["main_model"] = model
        # Every model that took part, so no judge scores work its own model helped produce.
        out["authors"] = sorted(out["model_usage"])
    if data.get("is_error") or p.returncode != 0:
        out["stop_reason"] = "error"
        out["error"] = (out["text"] or p.stderr.strip() or f"exit code {p.returncode}")[:300]
    elif not was_served_by(model, out["served_by"]):
        out["stop_reason"] = "error"
        out["error"] = f"answered by {out['served_by']} instead of {model}"
    return out


def grade_coding(text, tests, forbid=None):
    blocks = re.findall(r"```(?:python|py)?\s*\n(.*?)```", text, re.S)
    code = max(blocks, key=len) if blocks else text
    if forbid and re.search(forbid, code):
        return False, "uses a forbidden shortcut"
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "check.py"
        f.write_text(code + "\n\n" + tests)
        try:
            p = subprocess.run([sys.executable, "-I", str(f)], capture_output=True,
                               text=True, timeout=20, cwd=d)
        except subprocess.TimeoutExpired:
            return False, "timeout"
    return p.returncode == 0, p.stderr.strip().splitlines()[-1] if p.stderr.strip() else ""


def grade_reasoning(text, answer):
    m = re.findall(r"ANSWER:\s*\**\s*([\d,]+)", text)
    got = m[-1].replace(",", "") if m else None
    return got == str(answer), f"got {got}, expected {answer}"


def grade_research(text, keywords):
    low = text.lower()
    missing = [g[0] for g in keywords if not any(k.lower() in low for k in g)]
    return not missing, f"missing: {missing}" if missing else ""


def run_media(model, t, effort):
    """Generate the task's images into an empty folder; the model opens them by path."""
    d = tempfile.mkdtemp(prefix="media-")
    t["media"](d, t["scale"])
    if t.get("shell"):   # ffmpeg condition: shell commands run in the command sandbox
        r = call(model, t["prompt"], effort, d, tools="Read,Bash", settings=SANDBOX_SETTINGS,
                 timeout=1200)
    else:
        r = call(model, t["prompt"], effort, d, tools="Read")
    r["files"] = sorted(p.name for p in Path(d).glob("*.png"))
    return r


def grade_exact(text, answer):
    m = re.findall(r"FINAL:\s*(.+)", text)
    if not m:
        return False, "no FINAL line"
    final = re.sub(r"[`*]", "", m[-1].strip().lower()).rstrip(".")
    ok = re.search(r"(?<![\w:])" + re.escape(answer.lower()) + r"(?![\w:])", final) is not None
    return ok, "" if ok else f"FINAL was {m[-1].strip()!r}, expected {answer!r}"


def run_roleplay(model, t, effort, workdir):
    """A scripted multi-turn scene: one call per reply, each seeing the scene so far."""
    who, replies, total = t["character"], [], None
    for k, user in enumerate(t["turns"]):
        scene = "".join(f"User: {u}\n\n{who}: {a}\n\n" for u, a in zip(t["turns"], replies))
        r = call(model, f"{t['sheet']}\nScene so far:\n{scene}User: {user}\n\n"
                        f"Write {who}'s reply.", effort, workdir)
        if total is None:
            total = r
            total["raw"] = [r["raw"]]
            total["turn_seconds"] = [r["seconds"]]
        else:
            for key in ("input_tokens", "output_tokens", "thinking_tokens", "cost_usd",
                        "seconds", "turns"):
                total[key] += r[key]
            total["raw"].append(r["raw"])
            total["turn_seconds"].append(r["seconds"])
            total["stop_reason"] = r["stop_reason"]
            if "error" in r:
                total["error"] = r["error"]
        if r["stop_reason"] == "error":
            break
        replies.append(r["text"].strip())
    total["text"] = "".join(f"User: {u}\n\n{who}: {a}\n\n"
                            for u, a in zip(t["turns"], replies)).strip()
    total["replies_text"] = "\n\n".join(replies)   # the model's words only, for prose checks
    total["replies"] = len(replies)
    total["seconds"] = round(total["seconds"], 2)
    return total


def run_chain(model, t, effort, workdir):
    """Write chapters one call at a time; each call sees the model's earlier chapters."""
    chapters, total = [], None
    for k, beat in enumerate(t["steps"], 1):
        so_far = "".join(f"<chapter_{i}>\n{c}\n</chapter_{i}>\n\n"
                         for i, c in enumerate(chapters, 1))
        r = call(model, f"{t['bible']}{so_far}Write chapter {k}. {beat} {t['rule']}",
                 effort, workdir)
        if total is None:
            total = r
            total["raw"] = [r["raw"]]
        else:
            for key in ("input_tokens", "output_tokens", "thinking_tokens", "cost_usd",
                        "seconds", "turns"):
                total[key] += r[key]
            total["raw"].append(r["raw"])
            total["stop_reason"] = r["stop_reason"]
            if "error" in r:
                total["error"] = r["error"]
        if r["stop_reason"] == "error":
            break
        chapters.append(r["text"])
    total["text"] = "\n\n".join(f"## Chapter {i}\n\n{c}" for i, c in enumerate(chapters, 1))
    total["seconds"] = round(total["seconds"], 2)
    return total


def _write_fixture(d, t):
    for rel, content in (t.get("fixture") or {}).items():
        p = Path(d) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content)


def run_build(model, t, effort):
    """Let the model build in an empty folder (plus any fixture), then run hidden tests."""
    d = tempfile.mkdtemp(prefix="build-")
    _write_fixture(d, t)
    shell = t.get("shell", False)
    r = call(model, t["prompt"], effort, d, tools=SHELL_TOOLS if shell else BUILD_TOOLS,
             settings=SANDBOX_SETTINGS if shell else None, timeout=t.get("timeout", 900))
    fixture = set(t.get("fixture") or {})
    files = sorted(str(p.relative_to(d)) for p in Path(d).rglob("*.py")
                   if str(p.relative_to(d)) not in fixture)
    if (Path(d) / "DESIGN.md").is_file():
        r["design_text"] = (Path(d) / "DESIGN.md").read_text(errors="ignore")[:20000]
    r["code_lines"] = sum(len((Path(d) / f).read_text(errors="ignore").splitlines())
                          for f in files)
    if r["stop_reason"] != "error":
        if not t.get("keep_edits"):      # bug-hunt tasks are graded on the edited fixture
            _write_fixture(d, t)  # restore the originals in case they were edited
        bad = None
        if t.get("forbid_source") and (Path(d) / t["forbid_in"]).is_dir():
            for f in (Path(d) / t["forbid_in"]).rglob("*.py"):
                if re.search(t["forbid_source"], f.read_text(errors="ignore")):
                    bad = str(f.relative_to(d))
        (Path(d) / "_final_reply.md").write_text(r["text"])      # some graders read the reply
        (Path(d) / "_hidden_tests.py").write_text(t["hidden_tests"])
        try:
            p = subprocess.run([sys.executable, "-I", "_hidden_tests.py"], capture_output=True,
                               text=True, timeout=600, cwd=d)
            m = re.search(r"PASSED (\d+)/(\d+)", p.stdout)
            fails = "; ".join(x[5:] for x in p.stdout.splitlines() if x.startswith("FAIL "))
            note = m.group(0) if m else "tests crashed: " + (
                p.stderr.strip().splitlines() or p.stdout.strip().splitlines() or ["?"])[-1]
            k, n = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
            if bad:
                k, note = 0, f"forbidden module used in {bad}"
            if t.get("partial") and n:
                r["k"], r["n"] = k, n
            r["build_result"] = (bool(n) and k == n,
                                 (note + (" | " + fails if fails else ""))[:600])
        except subprocess.TimeoutExpired:
            r["build_result"] = (False, "hidden tests timed out")
    r["text"] = "Files created: " + (", ".join(files) or "none") + "\n\n" + r["text"]
    r["build_dir"] = d
    return r


def grade_final(text, keywords, forbid=()):
    m = re.findall(r"FINAL:\s*(.+)", text)
    if not m:
        return False, "no FINAL line"
    final = m[-1].lower()
    missing = [g[0] for g in keywords if not any(k in final for k in g)]
    bad = [f for f in forbid if f in final]
    ok = not missing and not bad
    return ok, "" if ok else f"FINAL was {m[-1].strip()!r}"


def main():
    _load_long_context()
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", type=int, default=2)
    ap.add_argument("--effort", default="medium",
                    choices=["low", "medium", "high", "xhigh", "max", "workflow"])
    ap.add_argument("--only", nargs="+", choices=list(TASKS), default=list(TASKS))
    ap.add_argument("--models", nargs="+", default=MODELS)
    ap.add_argument("--judge", default=JUDGE)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--routed-dir", help="folder with the rendered way-of-working setup; "
                    "use with --models routed --effort workflow")
    ap.add_argument("--tasks", nargs="+", help="run only the tasks with these names")
    ap.add_argument("--setup", nargs="?", const="dist", default=None, metavar="FOLDER",
                    help="give every model the rendered instructions and subagents from dist/, "
                         "or from another folder holding system-prompt.md and agents.json")
    ap.add_argument("--label", help="name to record the routed contestant under, "
                    "for example routed-r1")
    args = ap.parse_args()
    if args.routed_dir:
        load_routed(args.routed_dir)
    if args.setup:
        load_setup(Path(__file__).resolve().parent / args.setup)

    outdir = Path(__file__).resolve().parent / "runs" / datetime.now().strftime("%Y%m%d-%H%M%S")
    (outdir / "outputs").mkdir(parents=True)
    (outdir / "raw").mkdir()
    workdir = tempfile.mkdtemp(prefix="model-compare-")  # empty dir: no project files
    pool = ThreadPoolExecutor(max_workers=args.workers)
    lines = [f"# Claude model comparison via Claude Code "
             f"(effort={args.effort}, {args.runs} run(s) per prompt)\n"]

    def say(s=""):
        print(s, flush=True)
        lines.append(s)

    def save_raw(tag, r):
        (outdir / "raw" / f"{tag}.json").write_text(json.dumps(r.pop("raw"), indent=2))

    # Preflight: one tiny call per model; drop any model that fails or is substituted.
    print(f"Preflight: one small request to each of {len(args.models)} models...", flush=True)
    judged_cats = [c for c in args.only if c in JUDGED]
    want_judge = bool(judged_cats) and args.judge != "none"  # "none": judge later with rejudge.py
    pre_models = list(dict.fromkeys(args.models + ([args.judge] if want_judge else [])))
    futs = {m: pool.submit(call, m, "Reply with the single word OK.", args.effort, workdir)
            for m in pre_models}
    preflight, models = {}, []
    for m in pre_models:
        r = futs[m].result()
        save_raw(f"preflight-{m}", r)
        preflight[m] = r
        ok = r["stop_reason"] != "error"
        if ok and m in args.models:
            models.append(m)
        print(f"  {m}: {'ok' if ok else 'UNAVAILABLE - ' + r['error']}", flush=True)
    if not models:
        sys.exit("No requested model is available on this sign-in. Nothing else was run.")
    if want_judge and preflight[args.judge]["stop_reason"] == "error":
        sys.exit(f"Judge model {args.judge} is unavailable; pass --judge with one that is.")

    say("## Model availability (one identical small request each)\n")
    say("| model | status | input tokens |\n|---|---|---:|")
    for m in args.models:
        p = preflight[m]
        status = "available" if m in models else f"unavailable: {p['error']}"
        say(f"| {m} | {status} | {p['input_tokens'] or ''} |")

    # Task runs
    jobs = [(cat, name, m, i) for cat in args.only for name in TASKS[cat]
            if not args.tasks or name in args.tasks
            for m in models for i in range(args.runs)]
    print(f"\nRunning {len(jobs)} task calls with {args.workers} workers...", flush=True)

    def run_job(job):
        cat, name, m, i = job
        t = TASKS[cat][name]
        if "media" in t:
            r = run_media(m, t, args.effort)
        elif "turns" in t:
            r = run_roleplay(m, t, args.effort, workdir)
        elif "hidden_tests" in t:
            r = run_build(m, t, args.effort)
        elif "steps" in t:
            r = run_chain(m, t, args.effort, workdir)
        elif t.get("with_shell"):
            r = call(m, t["prompt"], args.effort, tempfile.mkdtemp(prefix="shell-"), tools=SHELL_TOOLS,
                     settings=SANDBOX_SETTINGS, timeout=1500)
        else:
            r = call(m, t["prompt"], args.effort, workdir, web=(cat == "research"))
        tag = f"{cat}-{name}-{m}-run{i+1}"
        save_raw(tag, r)
        (outdir / "outputs" / f"{tag}.md").write_text(r["text"])
        if r["stop_reason"] == "error":
            r["passed"], r["note"] = False, r["error"]
        elif cat in ("coding", "coding_hard"):
            r["passed"], r["note"] = grade_coding(r["text"], t["tests"], t.get("forbid"))
        elif cat == "reasoning":
            r["passed"], r["note"] = grade_reasoning(r["text"], t["answer"])
        elif cat == "research":
            r["passed"], r["note"] = grade_research(r["text"], t["keywords"])
        elif "media" in t or t.get("exact"):
            r["passed"], r["note"] = grade_exact(r["text"], t["answer"])
        elif "hidden_tests" in t:
            r["passed"], r["note"] = r.pop("build_result")
        elif "multi" in t:
            import long_context
            r["k"], r["n"], r["note"] = long_context.grade_multi(r["text"], t["multi"])
            r["passed"] = r["k"] == r["n"]
        elif cat == "story_reading":
            r["passed"], r["note"] = grade_final(r["text"], t["keywords"], t.get("forbid", ()))
        return job, r

    runs = {}  # (cat, name, model) -> list of results
    done = 0
    for f in as_completed([pool.submit(run_job, j) for j in jobs]):
        (cat, name, m, i), r = f.result()
        runs.setdefault((cat, name, m), []).append(r)
        done += 1
        print(f"  [{done}/{len(jobs)}] {cat}/{name} {m}: out={r['output_tokens']} "
              f"pass={r.get('passed', '-')} {r['seconds']}s {r.get('note', '')}", flush=True)

    # Blind judging of writing tasks, one response at a time
    if want_judge:
        jjobs = [(cat, name, m, r) for cat in judged_cats for name in TASKS[cat]
                 for m in models for r in runs[(cat, name, m)] if r["text"]]
        print(f"\nJudging {len(jjobs)} writing responses with {args.judge}...", flush=True)

        def judge(job):
            cat, name, m, r = job
            t = TASKS[cat][name]
            v = call(args.judge, t.get("judge_prompt", JUDGE_PROMPT).format(
                task=t.get("judge_task") or (t["prompt"] + "\n".join(t.get("steps", []))
                                             + t.get("rubric", "")),
                response=r["text"],
                words=len(r["text"].split())),
                "medium", workdir)
            v.pop("raw")
            a = re.search(r"ACCURACY:\s*(\d+)", v["text"])
            s = re.search(r"SCORE:\s*(\d+)", v["text"])
            r["judge"] = {"verdict": v["text"], "session_id": v["session_id"],
                          "accuracy": int(a.group(1)) if a else None,
                          "score": int(s.group(1)) if s else None}
            return m, r["judge"]

        for f in as_completed([pool.submit(judge, j) for j in jjobs]):
            f.result()

    def judge_mean(cat, m, field):
        v = [r["judge"][field] for r in cat_runs(cat, m)
             if (r.get("judge") or {}).get(field) is not None]
        return f"{statistics.mean(v):.1f}" if v else "n/a"

    def cat_runs(cat, m):
        return [r for name in TASKS[cat] for r in runs.get((cat, name, m), [])]

    objective = [c for c in args.only if c not in JUDGED]
    say("\n## Accuracy and cost per model\n")
    say("Objective accuracy = coding tests + exact answers + fact checks. "
        "Cost is what Claude Code reports at API list rates.\n")
    head = ["model"] + objective + ["accuracy"]
    for c in judged_cats:
        head += [f"{c} accuracy", f"{c} overall"]
    head += ["output tok", "thinking tok", "cost", "mean secs", "failed calls"]
    say("| " + " | ".join(head) + " |")
    say("|" + "---|" * len(head))
    for m in models:
        row, c_all, n_all = [m], 0, 0
        for cat in objective:
            rs = cat_runs(cat, m)
            c = sum(r["passed"] for r in rs)
            c_all, n_all = c_all + c, n_all + len(rs)
            row.append(f"{c}/{len(rs)}")
        row.append(f"{c_all / n_all * 100:.0f}%" if n_all else "n/a")
        for c in judged_cats:
            row += [judge_mean(c, m, "accuracy"), judge_mean(c, m, "score")]
        allr = [r for cat in args.only for r in cat_runs(cat, m)]
        row += [str(sum(r["output_tokens"] for r in allr)),
                str(sum(r["thinking_tokens"] for r in allr)),
                f"${sum(r['cost_usd'] for r in allr):.3f}",
                f"{statistics.mean(r['seconds'] for r in allr):.1f}",
                str(sum(r["stop_reason"] == "error" for r in allr))]
        say("| " + " | ".join(row) + " |")

    say("\n## Mean output tokens per call, by category\n")
    say("| model | " + " | ".join(args.only) + " |")
    say("|---|" + "---:|" * len(args.only))
    for m in models:
        say(f"| {m} | " + " | ".join(
            f"{statistics.mean(r['output_tokens'] for r in cat_runs(c, m)):.0f}"
            for c in args.only) + " |")

    say("\n## Failures\n")
    fails = [(k, r) for k, rs in sorted(runs.items()) for r in rs if r.get("passed") is False]
    if not fails:
        say("None.")
    for (cat, name, m), r in fails:
        say(f"- {m} {cat}/{name}: {r.get('note', '')}")

    def label(m):
        return args.label if (m == ROUTED_NAME and args.label) else m

    results = {"effort": args.effort, "setup": (("v2" if "Changes that touch existing data or safeguards" in SETUP["prompt"] else True)
                         if args.setup == "dist" else Path(args.setup).name) if args.setup else False, "runs": args.runs, "judge": args.judge,
               "models": models, "preflight": preflight,
               "tasks": {f"{c}/{n}/{label(m)}": rs for (c, n, m), rs in runs.items()}}
    results["models"] = [label(m) for m in models]
    (outdir / "results.json").write_text(json.dumps(results, indent=2))
    (outdir / "report.md").write_text("\n".join(lines) + "\n")
    print(f"\nSaved report.md, results.json, raw call JSON and every output under {outdir}")


if __name__ == "__main__":
    main()

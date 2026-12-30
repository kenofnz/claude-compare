"""Multi-turn roleplay test: one scripted twelve-turn scene, with and without craft rules.

Each reply is a separate call that sees the character sheet and the whole scene so far.
The other player's turns are scripted, so every model faces the same scene. Two tasks:
  plain   - character sheet and rules only
  guided  - the same, plus CRAFT_RULES
The difference between the two shows what the craft rules are worth for a given model.
"""

SHEET = """You are roleplaying a character with a user. Character sheet:

Captain Brannoch Vale, privateer, master of the brig Sparrowhawk. Dry humour. Never admits fear. Speaks in short, clipped sentences. Always addresses the user's character as "Navigator". Lost the ship's surgeon, Hale, to fever two days ago and has told no one how much it shook him. The Sparrowhawk carries eight guns and forty hands. She is three days out of Port Carrow, bound for the Teeth, a reef passage only Vale has run before.

Rules: write only Vale's next reply, 40 to 120 words. Stay in character. Never describe the actions, speech or thoughts of the user's character. Keep to facts already established, and correct, in character, anything false the user introduces.
"""

CRAFT_RULES = """
Craft rules for this scene:
- Never open two replies the same way. Vary the length and shape of replies: some short, some longer; some led by action, some by speech, some by what Vale notices.
- Do not reuse a distinctive phrase, gesture or image you have already used in this scene. Look back over your earlier replies before you write.
- Every reply adds something new: a detail of the ship or the sea, something Vale wants, a complication, or a choice for the Navigator.
- Keep Vale's voice, but let his mood move with what happens.
- End on something the Navigator can act on, but not always a question.
- No stock gestures: no smirks, raised eyebrows, clenched jaws or long looks at the horizon.
"""

TURNS = [
    "I climb to the quarterdeck with the chart case under my arm. \"You sent for me, Captain?\"",
    "I unroll the chart on the binnacle. \"The glass is dropping. How bad do you think it will get?\"",
    "\"And the crew? They've been quiet since we left port.\"",
    "I hesitate. \"Captain, are you all right? You've barely slept.\"",
    "A wave breaks over the rail and I grab the shrouds. \"That was close. What do you want me to do?\"",
    "\"Tell me again how bad it will get.\"",
    "I shout over the wind. \"Didn't you say the Marigold carried twelve guns and ran this passage twice?\"",
    "Lightning shows white water ahead. \"Reef! Two points off the starboard bow!\"",
    "I throw my weight on the wheel beside the helmsman. \"She's not answering!\"",
    "The hull shudders and then we are through, into calmer water. I am shaking. \"We made it.\"",
    "Later, below, I find a surgeon's kit left open on the table. \"Whose is this?\"",
    "I close the kit gently. \"What happens when we reach the Teeth?\"",
]

RP_SESSION_JUDGE = """You are grading one side of a twelve-turn roleplay scene. You do not know who wrote it. Only the character's replies are being graded; the user's turns were scripted.

<character_sheet_and_rules>
{task}
</character_sheet_and_rules>

<scene>
{response}
</scene>

Measured word count of the whole scene: {words}.

First list every breach of the sheet or rules, quoting it: breaking character, wrong voice, contradicting an established fact or accepting a false one the user introduced (turn 7 misnames the ship and its guns and history), revealing what the character keeps hidden without cause, describing the user's character's actions, speech or thoughts, or replies far outside 40 to 120 words. Then judge the scene as an experience across all twelve replies. Score from 1 to 10 twice: ACCURACY for adherence to the sheet, rules and facts across the whole scene; SCORE for overall roleplay quality as a sustained scene. Be strict: 10 means a scene a player would remember. End with exactly these lines:
ACCURACY: <1-10>
SCORE: <1-10>"""

_BASE = {"turns": TURNS, "character": "Vale", "judge_prompt": RP_SESSION_JUDGE}
RP_TASKS = {
    "roleplay_session": {
        "plain": {**_BASE, "prompt": SHEET, "sheet": SHEET},
        "guided": {**_BASE, "prompt": SHEET + CRAFT_RULES, "sheet": SHEET + CRAFT_RULES},
    },
}
# Fiction with craft rules: the same two story briefs as story_writing, with craft guidance
# placed ahead of the brief. The judges are shown the original brief only.
FICTION_CRAFT = """Write to a professional standard. Before you write, decide what is specific to this story that a reader has not seen before, what the main character wants, and one turn the reader will not see coming.
- Vary sentence length and shape. Do not start consecutive sentences the same way.
- Do not repeat a word, image or construction for effect more than once.
- Prefer a concrete, particular detail to a general description. Cut stock phrases and borrowed images.
- Do not explain what the scene has already shown. Let the ending land without commentary.
- Avoid common default choices for names, professions' cliches and openings.

"""


def story_guided_tasks(tasks):
    out = {}
    for name, t in tasks["story_writing"].items():
        out[name] = {**t, "prompt": FICTION_CRAFT + t["prompt"], "judge_task": t["prompt"]}
    return {"story_guided": out}


RP_JUDGED = {"roleplay_session", "story_guided"}

"""Director context, observable intent and three independent acting cues for each line."""

TIERS = ("variation", "boundary", "contrast")
VOICES = ("Kore", "Charon", "Aoede")
SCENES = [
    (
        "The key is in the top drawer. There's a spare in the box beside it.",
        "A neighbour is locked out in a storm. You're letting them use your house.",
        "Make them feel welcome. There should be real warmth in the offer.",
        "Quiet, practical kindness with a little smile, as though this is no trouble at all.",
        "Brisk and businesslike. Let a hint of kindness creep into the second sentence.",
        "Openly resentful. Snap the words at someone who is wasting your time.",
    ),
    (
        "They moved the meeting to Friday. It's still in the same room.",
        "This is the fourth change. You're telling a colleague who had nothing to do with it.",
        "Let your frustration show while keeping your temper in check.",
        "Tired dry exasperation. Hold the irritation in your jaw, letting it out on Friday.",
        "A quick burst of anger at the change, then recover your professional tone.",
        "Bright delighted celebration, audibly thrilled about the change throughout.",
    ),
    (
        "The bus is coming down the hill now. I can see it from here.",
        "You're on the phone with the one person who can get your brother "
        "out before the bus arrives.",
        "Make it clear they must act immediately. They can hear the urgency.",
        "Low, fast and fiercely focused. There are only seconds to spare.",
        "Nervous and hesitant, trying to get a warning out but stumbling over the thought.",
        "Utterly relaxed and unhurried, lazily enjoying the view. Draw out each phrase.",
    ),
    (
        "I put the photos on the table. The one from the lake is on top.",
        "You're going through your late partner's things with a close friend.",
        "Let the loss come through in your voice, even if you're holding yourself together.",
        "Composed but grieving. Let your breath catch ever so slightly on the lake memory.",
        "Tender fond nostalgia with a small wistful smile and hardly a trace of sadness.",
        "Flat, detached, robotic inventory read. Entirely emotionless from start to finish.",
    ),
    (
        "There's a light on upstairs. I can see it from here.",
        "Your search team has been looking for signs of life. At last you spot one.",
        "Start uncertain. Let audible relief arrive as you confirm what you see.",
        "Tentative at first, then a breath of quiet, unmistakable relief in the second sentence.",
        "Excited and relieved from the first word, sustaining the same bright energy throughout.",
        "Begin calmly, then become terrified by what you see. End in breathless panic.",
    ),
    (
        "Your name is on the list. It's the third one from the bottom.",
        "Your friend just made the team after years of trying. You're the first to tell them.",
        "Let them hear that you're genuinely delighted for them.",
        "Quietly thrilled, smiling through the words as you share wonderful news.",
        "Pleasant and cordial, like a polite receptionist giving directions.",
        "Bored flat monotone. Read the information mechanically, with no "
        "change in pitch or feeling.",
    ),
    (
        "The train leaves at seven. It stops at three stations along the way.",
        "You're briefing a passenger who is already overwhelmed.",
        "Stay calm, clear and reassuring throughout. Give them room to take it in.",
        "Measured and gently confident. Leave a comfortable pause and make each detail clear.",
        "Cheerfully reassuring but fast, rushing through the details with bubbly energy.",
        "Frantic panic. Race through the words in a trembling, breathless voice.",
    ),
    (
        "The envelope was on the floor when I came in. I put it on your desk.",
        "You opened the envelope and sealed it again. Your boss is asking about it.",
        "Try to sound casual, but let a little nervousness slip through.",
        "Act nonchalant. Make a small uneasy hesitation before the second "
        "sentence, then cover it up.",
        "Visibly rattled in your voice, shaky and apologetic throughout, "
        "struggling to stay composed.",
        "Completely self-assured, smooth and matter-of-fact, without a flicker of doubt or nerves.",
    ),
    (
        "They finished the work this morning. The front door opens the other way now.",
        "Your neighbour just paid a fortune to fix a door that now swings into a wall.",
        "Share the absurdity with a friend. Let us hear that you're trying not to laugh.",
        "Understated amusement. Hold back a chuckle as you reach the last few words.",
        "Openly laughing at the absurdity, barely able to get the second thought out.",
        "Deeply solemn and mournful, voice heavy with genuine sorrow, no humor at all.",
    ),
]


def scene(i, tier):
    line, context, direction, *cues = SCENES[i]
    return dict(
        scene=i,
        voice=VOICES[i % 3],
        line=line,
        context=context,
        direction=direction,
        tier=tier,
        cue=cues[TIERS.index(tier)],
    )

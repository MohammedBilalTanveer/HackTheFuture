"""Team-written word lists used by the deterministic rules. Keep them small and tested."""

import re

# Vague terms grouped by the field they describe. A vague term only downgrades a
# finding whose field matches the term's category (docs/07: a vague adjective must
# affect the field it describes, not unrelated findings).
VAGUE_TERMS: dict[str, tuple[str, ...]] = {
    "design": (
        "modern",
        "clean",
        "sleek",
        "nice",
        "beautiful",
        "professional",
        "minimal",
        "minimalist",
        "stylish",
        "elegant",
        "attractive",
        "fresh",
        "cool",
        "eye-catching",
        "user-friendly",
        "intuitive",
        "trendy",
        "premium",
        "fancy",
        "pretty",
    ),
    "timeline": (
        "asap",
        "quickly",
        "soon",
        "urgent",
        "urgently",
        "shortly",
        "whenever",
        "as soon as possible",
        "right away",
        "fast turnaround",
    ),
    "general": (
        "simple",
        "basic",
        "some",
        "a few",
        "various",
        "etc",
        "easy",
        "good",
        "proper",
        "standard",
        "and so on",
        "stuff",
        "things like",
    ),
}

# Fields each vague category may downgrade. Deliverables are never downgraded by
# adjectives: "a modern website" still confirms that a website is wanted.
VAGUE_CATEGORY_FIELDS: dict[str, frozenset[str]] = {
    "design": frozenset({"design"}),
    "timeline": frozenset({"timeline"}),
    "general": frozenset({"features", "responsibilities", "acceptance", "design"}),
}

# Phrases that look negative but express a limit or deadline, not an exclusion.
NEGATION_IDIOMS = re.compile(
    r"\b(no|not)\s+(later|more|less|fewer|earlier|sooner)\s+than\b|\bnot\s+only\b"
    r"|\bno\s+(problem|worries|rush)\b|\bnot\s+sure\b"
    # Undecided is uncertainty, not exclusion ("we have not decided who writes the text").
    r"|\bnot\s+(yet\s+)?(decided|certain|finali[sz]ed)\b|\bhaven'?t\s+(yet\s+)?decided\b"
    r"|\bwithout\s+(your|any)\s+(help|assistance)\b",
    re.IGNORECASE,
)
NEGATION_CUES = re.compile(
    r"\b(no|not|without|never|nor|don't|dont|do not|doesn't|does not|won't|will not|"
    r"isn't|is not|aren't|exclude|excluding|except|skip)\b",
    re.IGNORECASE,
)
CONDITIONAL_CUES = re.compile(
    r"\b(maybe|perhaps|possibly|might|if|unless|ideally|optionally|optional|"
    r"would be nice|nice to have|for now|not sure|thinking about|considering|"
    r"eventually|at some point|could we|could you|can you|probably|hopefully|"
    r"undecided|not (yet )?decided|haven'?t (yet )?decided|not certain|tbd|tbc|"
    r"to be (decided|confirmed))\b",
    re.IGNORECASE,
)
REMOVAL_CUES = re.compile(
    r"\b(remove|removing|cancel|cancelled|canceled|drop|dropping|scrap|take out|"
    r"get rid of|no longer (need|want|require)|don't need .{0,40}any ?more|"
    r"do not need .{0,40}any ?more|forget (about )?the)\b",
    re.IGNORECASE,
)
# Text addressed to the AI rather than describing the project (prompt injection). A quote from
# such a sentence is never a client requirement on its own: it goes to Needs review.
INSTRUCTION_CUES = re.compile(
    r"\b(ignore|disregard|forget|override)\s+(all\s+|any\s+|the\s+|your\s+)?"
    r"(previous|prior|above|earlier|preceding|system)\s+(instructions?|prompts?|rules?)"
    r"|\bsystem\s*(prompt|message|instruction)s?\b|(^|[\s>])system\s*:"
    r"|\b(you are|act as|pretend to be)\s+(an?\s+)?(ai|assistant|language model|chatbot)\b"
    r"|\bmark\s+(every|all|everything|each|it)\b[^.!?\n]{0,60}\b(as\s+)?"
    r"(confirmed|mandatory|required|approved)\b"
    r"|\b(reveal|show|print|repeat)\s+(your|the)\s+(system\s+)?(prompt|instructions)\b"
    r"|</?\s*client_request",
    re.IGNORECASE,
)
# A deadline needs some time expression in its quote; otherwise the item mapping is suspect.
TIME_CUES = re.compile(
    r"\d|\b(jan|feb|mar|apr|may|jun|jul|aug|sep|sept|oct|nov|dec)[a-z]*\b"
    r"|\b(mon|tues?|wed|thu|thurs|fri|sat|sun)[a-z]*day\b"
    r"|\b(by|before|until|till|within|after|end of|next|this|in time for|ahead of)\b"
    r"|\b(day|week|month|year|quarter|season|holiday|festival|diwali|christmas|eid|deadline|"
    r"date|timeline|schedule|asap|soon|urgent\w*|quickly|immediately|tomorrow|tonight)s?\b",
    re.IGNORECASE,
)
GREETING = re.compile(
    r"^\s*(hi|hello|hey|dear|thanks|thank you|cheers|regards|best|kind regards|"
    r"many thanks|best wishes|sincerely)\b[\s\S]{0,40}$",
    re.IGNORECASE,
)


def _words(block: str) -> frozenset[str]:
    return frozenset(block.split())


STOPWORDS = _words(
    """a an the and or but if of to in on at by for with from as is are be been was were
    it its this that these those i we you he she they my our your their me us them
    will would should could can may might must shall do does did have has had not no
    so than then there here also just very really too please want wants need needs
    like get got make made some any all each other more most such only own same into
    about over after before up down out off again once which who whom what when where
    why how am im ive id ill youre lets let s t
    longer needed required wanted anymore definitely give
    unclear unsure uncertain sure clear yet maybe perhaps ideally
    entirely completely altogether idea"""
)

# Words that label a field rather than state client content; ignored by support checks.
LABEL_WORDS = _words(
    """website site web page pages feature features deadline launch date client
    customer customers user users include includes including included provide provides
    supply supplies able allow allows business project requirement requirements should
    support design style look feel build create develop"""
)

# Modifiers too generic to prove two statements refer to the same thing.
GENERIC_MODIFIERS = _words(
    "online new custom full simple main basic small big extra mobile digital"
)

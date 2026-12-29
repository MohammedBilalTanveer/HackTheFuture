"""Vague-wording lexicon (English): terms by category, and the fields each category may flag."""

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

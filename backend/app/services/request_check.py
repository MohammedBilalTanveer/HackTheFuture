"""Plain warnings about what the deterministic rules cannot check in a request.

BriefReady's checklist is for websites and small web apps, and its rules read English. When a
request looks like something else, the user is told, rather than the website checklist being
applied silently. These are keyword heuristics: they warn, they never confirm anything.
"""

import re

from app.schemas.outputs import Notice

_MOBILE = re.compile(
    r"\b(mobile|android|ios|iphone|ipad|phone)\s+(app|application)s?\b|\bapp\s*store\b"
    r"|\bplay\s*store\b|\b(android|ios)\b|\bpush\s+notifications?\b",
    re.IGNORECASE,
)
_SHOP = re.compile(
    r"\b(cart|checkout|inventory|stock\s+levels?|shipping|delivery\s+charges?|refunds?|returns"
    r"|sku|discount\s+codes?|coupons?|gst|vat|sales\s+tax|product\s+catalogu?e|variants?)\b",
    re.IGNORECASE,
)
_SCRIPTS = {
    "Devanagari (Hindi)": re.compile(r"[\u0900-\u097F]"),
    "Kannada": re.compile(r"[\u0C80-\u0CFF]"),
}
_OTHER_SCRIPT = re.compile(r"[^\W\d_a-zA-Z\u00C0-\u024F\u0900-\u097F\u0C80-\u0CFF]")
# Romanised Hindi and Kannada words that rarely occur in English text.
ROMANISED = re.compile(
    r"\b(nahi|nahin|nahi+n?|chahiye|karna|karo|kijiye|hai|hain|aur|lekin|bhi|wala|wali"
    r"|beda|bedi|illa|beku|maadi|swalpa|aadre|mattu)\b",
    re.IGNORECASE,
)


def non_english(text: str) -> bool:
    """Wording the English-only rules cannot read: another script, or romanised Hindi/Kannada."""
    return bool(
        any(p.search(text) for p in _SCRIPTS.values())
        or _OTHER_SCRIPT.search(text)
        or ROMANISED.search(text)
    )


def check_request(text: str) -> list[Notice]:
    notices: list[Notice] = []
    if _MOBILE.search(text):
        notices.append(
            Notice(
                code="profile_mobile",
                title="This request mentions a mobile app",
                message=(
                    "BriefReady's checklist covers websites and small web apps. App-store release, "
                    "supported devices, offline use, permissions and push notifications are not "
                    "checked: ask the client about them separately."
                ),
            )
        )
    shop_terms = {m.group(0).lower() for m in _SHOP.finditer(text)}
    if len(shop_terms) >= 2:
        notices.append(
            Notice(
                code="profile_shop",
                title="This looks like an online shop",
                message=(
                    "Shop topics such as shipping, taxes, returns, stock and discounts are not on "
                    "the website checklist, so a missing answer there is not flagged."
                ),
            )
        )
    scripts = [name for name, p in _SCRIPTS.items() if p.search(text)]
    if scripts or _OTHER_SCRIPT.search(text) or len(set(ROMANISED.findall(text))) >= 2:
        named = " and ".join(scripts) if scripts else "a language other than English"
        notices.append(
            Notice(
                code="language",
                title="Part of this request is not in English",
                message=(
                    f"It contains {named}. BriefReady's rules read English only, so statements in "
                    "that wording are never marked Confirmed; they go to Needs review. Check them "
                    "against the original."
                ),
            )
        )
    return notices

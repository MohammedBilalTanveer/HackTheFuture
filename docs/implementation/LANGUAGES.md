# Language support

| Language | Status |
|---|---|
| English | **Supported**: all deterministic rules (negation, conditions, exclusions, vague words, dates, quantities) and the 38-case benchmark |
| Hindi (Devanagari) | **Detected, not supported** |
| Kannada (script) | **Detected, not supported** |
| English–Hindi mixed (romanised) | **Detected, not supported** (one benchmark case, web-034) |
| English–Kannada mixed (romanised) | **Detected, not supported** |
| Any other script | **Detected, not supported** |

"Detected" means BriefReady notices the wording and handles it safely. It does not mean it
understands it.

## What happens with non-English wording

- The workspace shows "Part of this request is not in English" and names the script.
- Any statement whose sentence contains another script, or common romanised Hindi or Kannada
  words (for example *nahi*, *chahiye*, *beda*, *beku*), is never marked Confirmed. It goes to
  Needs review with the reason "This wording is not in English; BriefReady's rules check
  English only."
- English sentences in the same request are checked as usual.
- The original text is never translated or changed. Quotes are matched against it exactly, so
  evidence offsets stay correct.

The AI provider may well extract Hindi or Kannada statements correctly. That alone is not
support: the deterministic rules that decide Confirmed, Unclear and Exclusion read English
only. The safeguard exists so an English-only rule never confirms wording it cannot read.

## Cost of the safeguard

On the benchmark's Hinglish case, statements a bilingual reader would label Confirmed go to
Needs review. That lowers rules-oracle status accuracy from 0.975 to 0.960 and causes no false
confirmations. Safety is chosen over coverage on purpose.

## What full support for a language would need

1. Negation, condition, removal and exclusion word lists, reviewed by a native speaker.
2. Vague-word lists and date and number formats (for example Hindi month names, lakh/crore).
3. Romanised spelling variants (*nahi*, *nahin*, *nai*).
4. At least 30 hand-labelled cases in that language, including mixed messages, labelled by a
   native speaker, with the benchmark run against both providers.
5. Only then: the language is listed as supported.

Code: `backend/app/services/request_check.py`. Tests: `backend/tests/unit/test_request_check.py`.

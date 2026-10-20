# Experience and German columns

Both `main.py` and standalone `python job_ranker_v2.py input.csv` now append seven columns to the ranked workbook:

| Column | Meaning |
| --- | --- |
| Experience Required | Numeric phrase or qualitative wording such as several years, initial experience, long-standing |
| Experience Min Years | Largest numeric lower bound in stated/required clauses; blank when unknown, optional, negated or conflicting |
| Experience Requirement | required, preferred, stated, not required, mixed / review, or not stated |
| Experience Evidence | Original matching clauses |
| German Required Level | Explicit CEFR level or descriptive wording such as fluent, good, basic; no inferred CEFR conversion |
| German Requirement | Same status vocabulary as experience |
| German Evidence | Original matching clauses |

`stated` means the description mentions the qualification without an explicit obligation or preference cue. `not stated` means unknown, not zero experience or no German requirement. Multiple matches are retained with ` | ` separators. Evidence is the authority when a qualification has alternatives, exceptions or conflicting clauses.

The parser uses case-insensitive DE/EN patterns with umlaut/transliteration normalization. It matches numeric years next to experience expressions, recognizes preference and negation cues, and limits German level matching around other named languages. It never turns *mehrjährig* into an invented year count or *fluent* into an assumed C1 level. It makes no API calls and adds no dependencies.

Additional vocabulary includes *erste praktische Erfahrung*, *Praxiserfahrung*, *fundierte Erfahrung*, *Berufseinsteiger*, *Quereinsteiger*, *Grundkenntnisse*, *konversationssicher*, *in Wort und Schrift*, *wünschenswert*, *idealerweise*, *von Vorteil*, *preferred*, *nice to have*, and explicit A1–C2 levels. These are supported examples, not findings from an attached workbook.

Existing title, experience and language exclusions, history deduplication and scoring remain unchanged. Extraction happens after those filters, so excluded jobs never reach these columns. This change does not reclassify jobs against a personal experience/German threshold. Keep unknown or ambiguous requirements available for review before introducing automatic exclusions.

Rules can miss unfamiliar wording or attach a modifier to the wrong qualification in a complex sentence. Shared modifiers across multiple languages can stay unspecified. For higher coverage, a later optional language-model pass can process ambiguous descriptions using the same fields and mandatory evidence quotations; it should not invent missing values.

Run focused checks with `python -m unittest discover -s tests -p test_job_requirements.py -v`.

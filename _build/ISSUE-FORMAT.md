# Anchored Intelligence: the issue file

One JSON file per issue in `_build/issues/IssueNN.json` makes the web issue, the email, the plain-text email and the LinkedIn copy (`python3 _build/build_issue.py _build/issues/IssueNN.json`, then `build_outside.py`). `specimen-issue30.json` shows every field filled in.

Text fields take light formatting: blank line = new paragraph, `**bold**`, `*italic*`, `[text](link)`, a line starting `> ` = pull quote, lines starting `- ` = list, `### ` = small heading.

| Field | From | Notes |
|---|---|---|
| `n`, `date` | NL-05 | edition number; Monday's date (YYYY-MM-DD) |
| `topic` | Topics database | `code`, `name`, `accent` (the Topic's Accent Hex), `mark` (Topic Mark image path, optional) |
| `episode` | Episode | `n`, `title`, links: `article`, `workbook`, `selfcheck`, `podcast` (any can be left out) |
| `title`, `subtitle`, `preview_line`, `library_desc` | NL-05 | preview line = email preheader; library_desc = one sentence for the Newsletter library (defaults to the subtitle) |
| `cover` | PR-07 newsletter cover, 1920×1080 | `src`, `alt` |
| `opening` | NL-01 | `heading`, `moment` (the Moment, one or two lines), `body` |
| `lens` | NL-02 | `heading`, `one_line` (the lens in one sentence), `body`, `where` (2–3 situations), `steps` (3–5 × `t` title, `d` detail), `pitfall`, `question` |
| `diagnosis` | NL-03 | `heading`, `case` (`name`, `kind`, `when`), optional `intro`, `parts`: `label` + `body`; mark the "what it does not explain" part `"limit": true` |
| `ashes` | NL-04 | `heading`, `person`, `context` (place, year), `series_no`, `body`, `asks` (what the life asks of the reader) |
| `journey` | NL-05 + Production Brief | `label`, `text`, `button`, `url`, optional `heading` |
| `signoff`, `sources` | NL-05 | sources: list of `section` + `text` (with links) |

Leave out any of `opening`, `lens`, `diagnosis`, `ashes` when the week does not support it; numbering and contents adjust.

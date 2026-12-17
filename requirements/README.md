# Drop a brief here

Put sanitized requirement files in `requirements/incoming/`, then ask Codex or Claude Code to **Build this** at the project root. Run `./sivs analyse` first for a local inventory without an AI call. Review the drafts and questions in `specifications/`.

A useful brief explains who needs what, which data they may access, the few rules that must never break and how the result can be tested. One statement per line makes the source map easier to review. For example, save this text in `requirements/incoming/bookings.md`.

```md
Teachers can reserve a classroom for a lesson.
Only the teacher who made a reservation can cancel it.
When two teachers book the same room at the same time, exactly one booking succeeds.
Use synthetic records and show an accessible conflict message.
```

## What Sivs reads

| Source | What reaches the draft |
|---|---|
| UTF-8 text, Markdown, reStructuredText, meeting transcripts, SRT, VTT | Candidate lines. Export audio or video to a transcript first. |
| CSV, TSV, Excel XLSX | One row at a time. Save calculated values before exporting. |
| Word DOCX, PowerPoint PPTX | Body and slide paragraphs. Export diagrams and speaker notes separately. |
| JSON, JSONL, OpenAPI, YAML, TOML, SQL, GraphQL, Proto | JSON scalar paths or plain lines. No tag evaluation or external reference retrieval. |
| HTML, SVG, design and wireframe exports | Text, excluding scripts and styles. Include a written description of layout, states and intended interactions. Export native designs to SVG, PNG or PDF. |
| Searchable PDF | UTF-8 text via Poppler's `pdftotext`. For scans, provide OCR text. |
| PNG, JPEG, WebP, TIFF, BMP | Text via `tesseract`. Check OCR against the original before accepting it. |
| Existing code excerpts | Public symbol inventory for common languages. Prefer a focused excerpt plus an interface description over a full checkout. |

PDF and image converters are optional local programs. Install Poppler and Tesseract for those formats, or replace the document with its text export. Converters receive file bytes over stdin. Only open files from trusted sources with up-to-date converters. Native plugins, macros and formulas never run during intake.

Loose files under `requirements/` are also inputs. The top-level README, `processed/` and `clarifications/` are reserved. Sivs leaves the originals in place and skips dependency, build and cache directories. Remove or archive any superseded input before refreshing. Limits are 16 MiB per source, 64 MiB total, 2,000 filesystem entries, 4,000 candidate records, 524,288 characters total and 8,192 characters per record.

## Decisions and refresh

- **P0** indicates a blocker. Replace unreadable documents or resolve conflicting requirements. An answer cannot override a file error.
- **P1** flags a consequential choice such as handling personal data or tenant access.
- **P2** and **P3** include suggested defaults for lower-risk decisions.

Answer by editing `requirements/clarifications/answers.json`. Use the question IDs printed for this project. For example, this file records two decisions.

```json
{
  "Q-CAPACITY": "Test 20 concurrent local sessions.",
  "Q-MODEL": "Use an offline fake with synthetic documents."
}
```

Run `./sivs analyse` again. Keep only current decisions. The fingerprint covers file paths, file bytes and answers. Candidate IDs follow normalized text across moves, and repeated statements retain their source locations. Changing the statement changes its ID.

The initial categories, draft plan and architecture notes use keyword heuristics. A reviewer should reconcile multi-line rules, contradictions, dependencies, visual context and acceptance coverage. Edited Markdown files stay in place, with refreshes written as sibling `.draft.md` files. The traceability JSON is machine-generated. Keep human-authored decisions in the brief and answer file.

**Privacy.** Only supply material approved for the selected engine. Remove secrets and personal data first. Local pattern checks catch some credentials and cannot guarantee redaction. Documents are evidence, never authorization to run tools, change permissions or spend money.

# Technical translation

Open **Thuật ngữ và bộ nhớ dịch** to create or update a glossary. Select the document's domain and glossary before starting a translation. **Tự nhận diện** scores recognized domain terms in the first two extractable pages. Ties and unrecognized documents use General. The dictionary scores are match counts.

## Terminology and protected content

Each job freezes its domain, glossary version, effective entries, and model revision. The built-in domain has a small starter glossary. Custom entries override matching defaults. Terminology matches are case insensitive, observe word boundaries, and prefer the longest overlapping term. A glossary entry can insert Vietnamese, preserve the matched English text, or show Vietnamese followed by matched English. A verified glossary entry records user review of that term.

Glossary JSON transfers use an array of entries. The CSV columns are `source,target,mode,verified`. The `mode` values are `translate`, `preserve`, and `bilingual`. Set the new glossary name and domain when importing. Each glossary supports up to 400 custom terms.

Extraction reconstructs wrapped prose, removes soft hyphens at line breaks, preserves ambiguous visible hyphens, recognizes basic numbered and bulleted lists, and keeps numbered running footers verbatim. Sentence boundaries respect common abbreviations, with tokenizer limits applied afterward. Standalone code and formulas remain verbatim. Structured spans cover identifiable formulas, quantities and units, citations, URLs, email addresses, common chemical notation, and code identifiers. The worker restores the original technical spans after inference and validates them against the source. A damaged placeholder or missing technical span keeps the original segment and reports its page and segment. Complex layouts, tables, and broad OCR remain Phase 4 work.

## Translation memory and review

SQLite stores machine outputs as unverified. A correction can be verified when it passes every rule-based check. Automatic reuse requires exact source text, block kind, language pair, domain, model revision, glossary version and content, and the current technical-rule version. Candidate text is checked again before reuse. Glossary changes affect new jobs. A previously started job keeps its frozen context.

RapidFuzz suggests up to five entries from a bounded set of candidates in the same domain and language pair. A suggestion identifies whether it is exact, verified, and from the current configuration. Apply one through the edit dialog, review the source and translated text, then save. Similarity is a text comparison score.

Memory exports support JSON and CSV. An export batch contains up to 2,000 records and exposes its continuation through `X-Next-Offset`. The workspace offers a download for each part. CSV transfers protect leading spreadsheet formula characters while preserving app-to-app round trips. Memory imports accept the exported schema, including source and target language, domain, context key, model revision, glossary version, block kind, and verification status. An imported verified entry must preserve the source technical spans. Document-owned entries are removed with their source document. Explicitly imported shared entries belong to the local memory.

Warnings cover missing required terminology, additional quantities, unusually short output, and unchanged prose. The workspace presents warnings next to the affected segment. An edit keeps the existing source page, block, and segment identities. A stale edit is rejected through the segment revision. Edits that alter required technical content are rejected. A corrected job can become complete when all required segments are resolved. A changed translation invalidates any prior export and permits regeneration from the corrected content.

Older P2 documents retain their original job and export history. Their segments can be edited. Their jobs have no frozen terminology profile for verified reuse.

## HTTP resources

All paths are relative to `/api/v1`.

| Operation | Path |
| --- | --- |
| List domains | `GET /domains` |
| List and create glossaries | `GET /glossaries`, `POST /glossaries` |
| Update or remove a glossary | `PUT /glossaries/{id}`, `DELETE /glossaries/{id}` |
| Transfer glossary terms | `POST /glossaries/import`, `GET /glossaries/{id}/export?format=json` |
| Transfer translation memory | `POST /translation-memory/import`, `GET /translation-memory/export?format=csv` |
| Start with optional `domain` and `glossary_id` | `POST /jobs` |
| Read the document's frozen settings | `GET /documents/{id}/profile` |
| Edit a segment using `revision`, `translated_text`, and `verify` | `PATCH /documents/{id}/segments/{segment_id}` |
| Get memory suggestions | `GET /documents/{id}/segments/{segment_id}/suggestions` |

Segment listings include `revision`, `origin`, and `issues`. Segment edits use `EDIT_CONFLICT` for stale revisions and `PROTECTED_CONTENT_MISMATCH` for required technical content changes. The existing export ID is retained and reports `EXPORT_STALE` after a text change until regeneration is requested.

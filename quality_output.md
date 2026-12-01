Act as an NLP Engineer and technical translation quality reviewer.

Evaluate the current English-to-Vietnamese translation pipeline using representative technical documents.

Prioritize:

- Semantic fidelity.
- Technical terminology.
- Grammatical correctness.
- Translation completeness.
- Preservation of numbers and units.
- Preservation of formulas.
- Preservation of source code.
- Consistency across paragraphs.
- Consistency across chapters.

Create or extend a benchmark dataset with legitimate reference translations.

Compare the raw translation engine against the enhanced pipeline using glossary, preprocessing, and post-processing.

Measure chrF, SacreBLEU, terminology accuracy, protected-content preservation, processing throughput, and peak RAM usage where applicable.

Do not fabricate results or equate automated metrics with perfect semantic accuracy.

Identify the most impactful translation problems and implement evidence-based improvements.

Maintain CPU-only and offline execution.

Update docs/BENCHMARK.md, TASKS.md, PROGRESS.md, and KNOWN_LIMITATIONS.md.

Report findings and actual measurements in Vietnamese.
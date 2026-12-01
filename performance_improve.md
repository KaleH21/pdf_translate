Act as a Senior Performance Engineer specializing in CPU-only NLP and large document processing.

Read the project instructions and architecture documentation.

Profile the existing application before making optimizations.

Investigate:

- Translation inference latency.
- Peak RAM usage.
- Model loading overhead.
- CPU thread utilization.
- Translation batch sizes.
- Tokenizer performance.
- OCR performance.
- PDF extraction performance.
- SQLite query performance.
- Background job execution.
- Translation Memory cache efficiency.
- Frontend PDF rendering.

Prioritize measurable improvements without compromising translation fidelity.

Do not introduce GPU dependencies, cloud services, API keys, or large language models.

Record baseline measurements and compare them with actual post-optimization results.

Add regression tests where appropriate.

Update docs/PERFORMANCE.md, TASKS.md, and PROGRESS.md.

Report the results in Vietnamese.
# English-to-Vietnamese model evaluation

This plan supports P1-01 model selection and P1-02 provider verification. Record the adopted model in the [model selection ADR](adr/006-model-selection.md) and the [license inventory decision](adr/008-licensing.md). Candidate availability, licensing, and measured results are established during the evaluation.

## Candidate gates

1. Verify the source repository, exact revision, supported language direction, and tokenizer requirements against the model owner's material. Record evidence for the model weights, tokenizer, and any converted artifacts relevant to the intended distribution.
2. Prepare the runtime files in an explicit setup step. Record preparation commands, tool versions, CTranslate2 format and CPU compute type, model and tokenizer files, and checksums where available. Keep preparation dependencies outside the normal runtime.
3. After setup, disconnect external networking and initialize the real provider from local files. Run the seed cases below on Windows using CPU and the actual tokenizer. Verify that missing or incompatible local assets produce actionable errors.
4. Confirm that supported inputs are segmented and batched within actual tokenizer limits, including boundary cases. Verify that all source text is either translated, retained as protected content, or reported as a failure. Record any compatibility limits and quality issues before recommending adoption.

If no candidate meets the gates, record the evidence and revise the selection in the ADR before integrating a production provider. At adoption, populate `resources/model-manifest.json` with model ID and revision, source and target languages, license, runtime format and compute type, tokenizer requirements, expected local files, and integrity data where available.

## Synthetic seed cases

The Vietnamese references are authored for this project. Review other valid phrasings against the source meaning. Use these cases for smoke tests and expand to a versioned, synthetic or appropriately licensed multi-domain reference set for the P1-02 baseline. Identify each case by its ID and record fixture provenance.

| ID | English source | Vietnamese reference | Required meaning or preservation |
| --- | --- | --- | --- |
| MT-01 | The learning rate was reduced after the loss stopped decreasing. | Tốc độ học được giảm sau khi hàm mất mát ngừng giảm. | Keep the ordering of the two events. |
| MT-02 | Do not retry the request after the connection is closed. | Không thử lại yêu cầu sau khi kết nối đã đóng. | Preserve the prohibition and its condition. |
| MT-03 | The sensor records 3.50 V every 10 ms. | Cảm biến ghi nhận 3.50 V mỗi 10 ms. | Preserve the two values, units, and recording interval. |
| MT-04 | The method in [12] assumes independent samples. | Phương pháp trong [12] giả định các mẫu độc lập. | Preserve the citation and the independence assumption. |
| MT-05 | Run `print(value)` after the loop. | Chạy `print(value)` sau vòng lặp. | Preserve the code and the timing of execution. |
| MT-06 | The total is given by `x = a + b`. | Tổng được tính theo công thức `x = a + b`. | Preserve the expression as written. |

For raw-model comparisons, record what happens to protected literals. For the integrated PDF baseline, expected preservation is checked after the protection and restoration pipeline runs. Keep raw-model outputs and integrated pipeline results identifiable in the evaluation record.

The versioned [synthetic fixture](../resources/model-seed.json) adds six cases covering systems, instrumentation, numerical reporting, and materials. All twelve English sentences and Vietnamese references were authored for DocuTranslate.

## Measurement and acceptance evidence

- Freeze and identify the fixture revision, model revision, OS, CPU, installed RAM, runtime version, tokenizer, compute type, thread count, beam size, and batch settings for each run. Compare candidates using the same inputs and disclose any differing settings.
- Record model loading time separately from warmed inference. Record elapsed inference time, translated segments per second, CPU utilization, and peak resident memory for the provider process. State the sampling method and whether the measurement includes model loading. Repeat comparable runs and report the observed range or median.
- Report segment completeness, preserved-literal checks, and human review findings. Check omissions, negation, relationships, and terminology. Report chrF or SacreBLEU with tool/version and settings for an expanded reference set if calculated. A seed run does not establish representative translation quality.
- P1-01 evidence consists of candidate gate results, the updated ADR and manifest, and a real offline inference record. P1-02 evidence includes deterministic provider tests for missing assets and tokenizer limits, a reference evaluation, and measured throughput and RAM on documented hardware. Record measurements before setting performance targets for long documents.

## Phase 1 evidence

Helsinki-NLP OPUS-MT EN–VI revision `989c9fb9ec63987901022baf0182dcec3e149be6` passed the local CPU compatibility check. The source checkpoint SHA-256 matched the publisher's Hub metadata. Conversion with CPU PyTorch 2.9.1, Transformers 4.57.6, and CTranslate2 4.9.1 produced a 73,683,315-byte INT8 `model.bin` with SHA-256 `1d18bc1c4fa11ac7535cf62e9e4cf2fc437666368e9c2e15263fee0dea101b26`. See the [manifest](../resources/model-manifest.json) and [model selection decision](adr/006-model-selection.md).

Windows baseline used Python 3.12.1, an Intel Core i5-1135G7 with four cores and eight logical processors, and 11.65 GiB RAM reported by Windows. CTranslate2 used INT8, one inference worker, two CPU threads, beam size four, and 12 short fixture segments per benchmark iteration. The benchmark disabled Python socket activity for model loading and inference and ran `uv` in offline mode. Five warmed measurements were collected in each of three fresh processes.

| Measurement | Observed range |
| --- | --- |
| Load verified local model | 0.221–0.232 s |
| First 12-segment inference | 0.511–0.550 s |
| Warmed throughput, median in each process | 20.7–24.4 segments/s |
| Warmed process CPU time ÷ wall time, median | 197–200% of one logical core |
| Peak Windows process working set, including model load and long-input check | 248.2–248.5 MiB |

The 12 outputs were complete and identical across the repeated Windows measurements. A separate concatenated-input check covered every source character in six spans. The longest encoded span used 232 tokens, including special tokens, within the 256-token budget. Full synthetic results and metrics were written to `data/model-evaluation-windows-1.json` through `data/model-evaluation-windows-3.json`.

| Reference check | Raw model observation |
| --- | --- |
| Ordering and negation | MT-01 retained event ordering and MT-02 preserved the prohibition after connection close. |
| Citations and units | MT-04 kept `[12]` and MT-08 kept `2 MPa`. MT-03 corrupted both unit expressions, producing `3.50 lần V` and `10m`. |
| Code, equations, and filenames | MT-05 changed `print(value)`. MT-06 kept the equation itself but changed the delimiters. MT-12 changed the filename. |
| Technical meaning | MT-09 preserved `NA` but mistranslated the instruction to exclude readings and the statistical term “median.” MT-07 used a customer sense of “client.” |

Three of eight exact literal checks passed in raw inference. These samples establish CPU operability and reproducibility for the proof of concept. PDF MVP adoption requires the protection and restoration tests for technical literals and further review of translation meaning. The measured speed only covers this short synthetic workload.

The same converted files also passed real-model inference in a Debian 12 container with `--network none`, Python 3.12.16, and the same thread, beam, and token settings. The container run measured 13.1 warmed median segments/s and 565.0 MiB peak process RSS. These are container-specific smoke measurements. Conversion was verified on Windows.

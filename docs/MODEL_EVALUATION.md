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

## Measurement and acceptance evidence

- Freeze and identify the fixture revision, model revision, OS, CPU, installed RAM, runtime version, tokenizer, compute type, thread count, beam size, and batch settings for each run. Compare candidates using the same inputs and disclose any differing settings.
- Record model loading time separately from warmed inference. Record elapsed inference time, translated segments per second, CPU utilization, and peak resident memory for the provider process. State the sampling method and whether the measurement includes model loading. Repeat comparable runs and report the observed range or median.
- Report segment completeness, preserved-literal checks, and human review findings. Check omissions, negation, relationships, and terminology. Report chrF or SacreBLEU with tool/version and settings for an expanded reference set if calculated. A seed run does not establish representative translation quality.
- P1-01 evidence consists of candidate gate results, the updated ADR and manifest, and a real offline inference record. P1-02 evidence includes deterministic provider tests for missing assets and tokenizer limits, a reference evaluation, and measured throughput and RAM on documented hardware. Record measurements before setting performance targets for long documents.

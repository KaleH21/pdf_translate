import argparse
import json
import platform
import sys
from pathlib import Path
from statistics import median
from time import perf_counter, process_time

from docutranslate.storage import REPO_ROOT, StoragePaths


def _deny_network(event: str, _: tuple[object, ...]) -> None:
    if event.startswith("socket.") and event != "socket.gethostname":
        raise RuntimeError(f"Network access is disabled for this benchmark ({event})")


def _peak_rss_bytes() -> int:
    if sys.platform == "win32":
        import ctypes

        class Counters(ctypes.Structure):
            _fields_ = [
                ("size", ctypes.c_uint32),
                ("page_faults", ctypes.c_uint32),
                ("working_sets_and_quotas", ctypes.c_size_t * 8),
            ]

        counters = Counters()
        counters.size = ctypes.sizeof(counters)
        handle = ctypes.c_void_p(-1)  # Pseudo-handle for the current process.
        if not ctypes.windll.psapi.GetProcessMemoryInfo(
            handle,
            ctypes.byref(counters),
            counters.size,
        ):
            raise OSError("Could not read peak process working set")
        return counters.working_sets_and_quotas[0]

    import resource

    units = 1 if sys.platform == "darwin" else 1024
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * units)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Run the synthetic local EN–VI baseline."
    )
    parser.add_argument("--threads", type=int, default=2)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")

    sys.addaudithook(_deny_network)
    from docutranslate.translation.opus import OpusTranslator

    resources = REPO_ROOT / "resources"
    manifest = json.loads(
        (resources / "model-manifest.json").read_text(encoding="utf-8")
    )
    fixture = json.loads((resources / "model-seed.json").read_text(encoding="utf-8"))
    model_dir = (
        StoragePaths.from_environment().root / "models" / manifest["install_directory"]
    )
    started = perf_counter()
    provider = OpusTranslator(model_dir, threads=args.threads)
    load_seconds = perf_counter() - started

    inputs = [case["source"] for case in fixture["cases"]]
    started = perf_counter()
    output = provider.translate_batch(inputs)
    cold_seconds = perf_counter() - started
    samples = []
    for _ in range(args.repeats):
        started, cpu_started = perf_counter(), process_time()
        repeated = provider.translate_batch(inputs)
        seconds, cpu_seconds = perf_counter() - started, process_time() - cpu_started
        if repeated != output:
            raise RuntimeError("Repeated inference changed the fixture output")
        samples.append({"seconds": seconds, "cpu_seconds": cpu_seconds})

    # Exercise actual-token segmentation independently from the short reference samples.
    long_input = " ".join(inputs * 8)
    translated = list(provider.translate_text(long_input))
    if "".join(item.source.text for item in translated) != long_input:
        raise RuntimeError("Long text did not preserve complete source offsets")

    warmed_median = median(sample["seconds"] for sample in samples)
    metrics = {
        "model": manifest["id"],
        "revision": manifest["revision"],
        "fixture": fixture["revision"],
        "platform": platform.platform(),
        "processor": platform.processor(),
        "python": platform.python_version(),
        "runtime": manifest["runtime"]["version"],
        "threads": args.threads,
        "beam_size": 4,
        "batch_segments": len(inputs),
        "input_token_budget": manifest["runtime"]["default_input_token_budget"],
        "load_seconds": load_seconds,
        "cold_seconds": cold_seconds,
        "warmed_samples": samples,
        "warmed_median_segments_per_second": len(inputs) / warmed_median,
        "peak_rss_mib": _peak_rss_bytes() / (1024 * 1024),
        "long_input_segments": len(translated),
        "long_input_max_tokens": max(
            provider.token_count(item.source.text) for item in translated
        ),
    }
    results = [
        {
            "id": case["id"],
            "translation": result,
            "reference": case["reference"],
            "missing_literals": [
                literal for literal in case["literals"] if literal not in result
            ],
        }
        for case, result in zip(fixture["cases"], output, strict=True)
    ]
    report = json.dumps(
        {"metrics": metrics, "results": results}, ensure_ascii=False, indent=2
    )
    if args.report:
        args.report.write_text(report + "\n", encoding="utf-8")
    else:
        print(report)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""build_voice_packs.py - Build balanced GitHub-safe offline voice pack archives.

Groups Piper voice models (.onnx + .onnx.json) by locale and splits any locale
larger than MAX_PACK_BYTES (default 1.5 GB) into balanced .tar.gz archives so
every release asset stays comfortably under GitHub's 2.0 GiB ceiling.
"""

from __future__ import annotations

import argparse
import collections
import math
import pathlib
import sys
import tarfile

DEFAULT_MAX_PACK_BYTES = 1_500_000_000  # 1.5 GB safety cap (< 2.0 GiB GitHub limit)


def group_models_by_locale(models_dir: pathlib.Path) -> dict[str, list[tuple[int, list[pathlib.Path]]]]:
    """Return {locale: [(pair_bytes, [onnx_path, json_path]), ...]} sorted descending by size."""
    grouped: dict[str, list[tuple[int, list[pathlib.Path]]]] = collections.defaultdict(list)
    for onnx_path in sorted(models_dir.iterdir()):
        if not onnx_path.is_file() or not onnx_path.name.lower().endswith(".onnx"):
            continue
        stem = onnx_path.stem
        locale = stem.split("-", 1)[0] if "-" in stem else "other"
        files = [onnx_path]
        # Match .onnx.json case-insensitively
        json_candidate = None
        expected_lower = f"{onnx_path.name}.json".lower()
        for entry in models_dir.iterdir():
            if entry.is_file() and entry.name.lower() == expected_lower:
                json_candidate = entry
                break
        if json_candidate is None:
            raise ValueError(f"Voice model '{onnx_path.name}' is missing its required .onnx.json sidecar.")
        files.append(json_candidate)
        pair_size = sum(f.stat().st_size for f in files)
        grouped[locale].append((pair_size, files))

    for locale in grouped:
        grouped[locale].sort(key=lambda item: (-item[0], item[1][0].name.lower()))
    return dict(sorted(grouped.items()))


def partition_balanced(
    items: list[tuple[int, list[pathlib.Path]]],
    max_pack_bytes: int = DEFAULT_MAX_PACK_BYTES,
) -> list[list[list[pathlib.Path]]]:
    """Partition model pairs into the minimum number of roughly equal bins <= max_pack_bytes."""
    total = sum(size for size, _ in items)
    if not items:
        return []
    num_bins = max(1, math.ceil(total / max_pack_bytes))
    while True:
        bins: list[list[list[pathlib.Path]]] = [[] for _ in range(num_bins)]
        bin_sizes = [0] * num_bins
        for size, files in sorted(items, key=lambda item: -item[0]):
            target = min(range(num_bins), key=lambda i: bin_sizes[i])
            bins[target].append(files)
            bin_sizes[target] += size
        if max(bin_sizes) <= max_pack_bytes or num_bins >= len(items):
            return bins
        num_bins += 1


def build_voice_packs(
    models_dir: pathlib.Path,
    out_dir: pathlib.Path,
    version: str,
    max_pack_bytes: int = DEFAULT_MAX_PACK_BYTES,
    compress_level: int = 1,
) -> list[pathlib.Path]:
    """Create ReadAloud-{version}-voices-{locale}[-partN].tar.gz packs in out_dir."""
    out_dir.mkdir(parents=True, exist_ok=True)
    for stale in out_dir.glob(f"ReadAloud-{version}-voices-*.tar.gz"):
        stale.unlink()

    grouped = group_models_by_locale(models_dir)
    if not grouped:
        raise ValueError(f"No .onnx voice models found in {models_dir}")
    created: list[pathlib.Path] = []
    for locale, items in grouped.items():
        bins = partition_balanced(items, max_pack_bytes=max_pack_bytes)
        for idx, file_pairs in enumerate(bins, start=1):
            suffix = f"-part{idx}" if len(bins) > 1 else ""
            archive_path = out_dir / f"ReadAloud-{version}-voices-{locale}{suffix}.tar.gz"
            with tarfile.open(archive_path, "w:gz", compresslevel=compress_level) as tf:
                for pair in sorted(file_pairs, key=lambda p: p[0].name.lower()):
                    for f in pair:
                        tf.add(f, arcname=f.name)
            created.append(archive_path)
            print(
                f"Created {archive_path.name}: {len(file_pairs)} voice(s), "
                f"{archive_path.stat().st_size / (1024 * 1024):.1f} MiB"
            )
    return created


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build balanced offline voice pack archives.")
    parser.add_argument("--models-dir", type=pathlib.Path, required=True)
    parser.add_argument("--out-dir", type=pathlib.Path, required=True)
    parser.add_argument("--version", required=True)
    parser.add_argument("--max-pack-bytes", type=int, default=DEFAULT_MAX_PACK_BYTES)
    args = parser.parse_args(argv)
    if not args.models_dir.is_dir():
        print(f"Models directory not found: {args.models_dir}", file=sys.stderr)
        return 1
    build_voice_packs(args.models_dir, args.out_dir, args.version, args.max_pack_bytes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

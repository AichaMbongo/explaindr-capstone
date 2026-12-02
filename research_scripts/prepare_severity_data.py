"""Read-only image audit and provisional, duplicate-grouped severity splits.

Sources are never renamed, copied, resized or overwritten. Requires Pillow and
NumPy. Training/augmentation are deliberately outside this preparation module.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import sys
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageStat

GRADES = {0: "No apparent DR", 1: "Mild NPDR", 2: "Moderate NPDR",
          3: "Severe NPDR", 4: "Proliferative DR"}
EXTENSIONS = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def read_labels(path, id_column, grade_column):
    """Require named columns, unambiguous image IDs and integer grades 0..4."""
    result = []
    seen = set()
    with Path(path).open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        if id_column not in headers or grade_column not in headers:
            raise ValueError(f"Required columns missing in {path}: {id_column}, {grade_column}")
        for number, row in enumerate(reader, 2):
            if not any(str(x or "").strip() for x in row.values()):
                continue
            image_id = str(row[id_column] or "").strip()
            if not image_id or Path(image_id).name != image_id or any(x in image_id for x in ("/", "\\", ":")):
                raise ValueError(f"Unsafe or empty image ID at {path}:{number}")
            if image_id in seen:
                raise ValueError(f"Duplicate label ID at {path}:{number}: {image_id}")
            raw = str(row[grade_column] or "").strip()
            if raw not in {"0", "1", "2", "3", "4"}:
                raise ValueError(f"Invalid DR grade at {path}:{number}: {raw!r}")
            seen.add(image_id)
            result.append((image_id, int(raw)))
    if not result:
        raise ValueError(f"No labelled rows in {path}")
    return result


def load_source(kind, root):
    root = Path(root).resolve()
    if kind == "aptos":
        specs = [("labelled", root / "train.csv", root / "train_images", "id_code", "diagnosis")]
    elif kind == "idrid":
        specs = [
            ("official_train", root / "2. Groundtruths" / "a. IDRiD_Disease Grading_Training Labels.csv",
             root / "1. Original Images" / "a. Training Set", "Image name", "Retinopathy grade"),
            ("official_test", root / "2. Groundtruths" / "b. IDRiD_Disease Grading_Testing Labels.csv",
             root / "1. Original Images" / "b. Testing Set", "Image name", "Retinopathy grade"),
        ]
    else:
        raise ValueError(f"Unsupported dataset: {kind}")
    records, provenance, extras = [], [], []
    for source_split, labels, directory, id_col, grade_col in specs:
        parsed = read_labels(labels, id_col, grade_col)
        files = sorted(p for p in directory.iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONS)
        by_id = defaultdict(list)
        for path in files:
            by_id[path.stem].append(path)
        used = set()
        for image_id, grade in parsed:
            candidates = by_id.get(image_id, [])
            if len(candidates) > 1:
                raise ValueError(f"Ambiguous image file for {source_split}:{image_id}")
            path = candidates[0] if candidates else directory / (image_id + (".png" if kind == "aptos" else ".jpg"))
            used.add(path)
            records.append({"uid": f"{kind}:{source_split}:{image_id}", "dataset": kind,
                            "source_split": source_split, "image_id": image_id,
                            "label": grade, "grade_name": GRADES[grade], "path": str(path),
                            "patient_id": "", "patient_id_status": "not_supplied_by_label_csv"})
        extras.extend(str(p) for p in files if p not in used)
        provenance.append({"source_split": source_split, "csv": str(labels),
                           "csv_sha256": file_hash(labels), "rows": len(parsed)})
    return records, provenance, extras


def phash(image):
    """63 non-DC low-frequency DCT bits. Similarity is a review flag only."""
    pixels = np.asarray(image.convert("L").resize((32, 32), Image.Resampling.LANCZOS), dtype=np.float64)
    x = np.arange(32)
    basis = np.cos(np.pi * (2 * x[None, :] + 1) * np.arange(8)[:, None] / 64)
    low = (basis @ pixels @ basis.T).flatten()[1:]
    bits = low > np.median(low)
    value = 0
    for bit in bits:
        value = (value << 1) | int(bit)
    return f"{value:016x}"


def audit_image(record):
    r = dict(record)
    r.update(read_status="error", sha256="", pixel_sha256="", phash="", width="", height="",
             mode="", exif_orientation="", flags="", error="")
    path = Path(r["path"])
    try:
        r["sha256"] = file_hash(path)
        with Image.open(path) as image:
            image.verify()
        with Image.open(path) as image:
            image.load()
            r.update(width=image.width, height=image.height, mode=image.mode,
                     exif_orientation=int(image.getexif().get(274, 1)))
            rgb = image.convert("RGB")
            h = hashlib.sha256(f"RGB:{rgb.width}x{rgb.height}:".encode())
            h.update(rgb.tobytes())
            r["pixel_sha256"] = h.hexdigest()
            r["phash"] = phash(rgb)
            stat = ImageStat.Stat(rgb.convert("L").resize((128, 128)))
            flags = []
            if min(rgb.size) < 256:
                flags.append("small_dimensions_review")
            if stat.stddev[0] < 2:
                flags.append("near_constant_review")
            if stat.mean[0] < 10:
                flags.append("very_dark_review")
            if r["exif_orientation"] != 1:
                flags.append("exif_orientation_review")
            r["flags"] = ";".join(flags)
        r["read_status"] = "ok"
    except (OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        r["error"] = f"{type(exc).__name__}: {exc}"
    return r


def compare_records(records, distance=4):
    exact_by_hash = defaultdict(list)
    names = defaultdict(list)
    for r in records:
        names[r["image_id"]].append(r)
        if r["read_status"] == "ok":
            exact_by_hash[r["pixel_sha256"]].append(r)
    exact = []
    for digest, members in exact_by_hash.items():
        if len(members) > 1:
            exact.append({"pixel_sha256": digest, "uids": "|".join(r["uid"] for r in members),
                          "count": len(members), "labels": "|".join(map(str, sorted({r["label"] for r in members}))),
                          "label_conflict": len({r["label"] for r in members}) > 1,
                          "source_splits": "|".join(sorted({r["source_split"] for r in members}))})
    collisions = [{"image_id": name, "uids": "|".join(r["uid"] for r in members),
                   "labels": "|".join(str(r["label"]) for r in members),
                   "same_pixels": len({r["pixel_sha256"] for r in members}) == 1}
                  for name, members in names.items() if len(members) > 1]
    near = []
    valid = [r for r in records if r["read_status"] == "ok"]
    for i, a in enumerate(valid):
        ah = int(a["phash"], 16)
        for b in valid[i + 1:]:
            if a["pixel_sha256"] == b["pixel_sha256"]:
                continue
            d = (ah ^ int(b["phash"], 16)).bit_count()
            if d <= distance:
                near.append({"uid_a": a["uid"], "uid_b": b["uid"], "phash_distance": d,
                             "label_a": a["label"], "label_b": b["label"],
                             "source_split_a": a["source_split"], "source_split_b": b["source_split"],
                             "decision": "pending_manual_review"})
    return exact, collisions, near


def provisional_split(records, seed=42):
    """70/15/15 by per-class exact-image groups; never claim patient isolation."""
    if any(r["read_status"] != "ok" for r in records):
        raise ValueError("Missing/unreadable images need a documented decision before splitting")
    grouped = defaultdict(list)
    for r in records:
        if r["dataset"] != "aptos":
            raise ValueError("IDRiD official source splits must be preserved")
        grouped[r["pixel_sha256"]].append(r)
    by_class = defaultdict(list)
    for key, members in grouped.items():
        labels = {r["label"] for r in members}
        if len(labels) != 1:
            raise ValueError("Exact duplicate image has conflicting labels; resolve first")
        by_class[members[0]["label"]].append(key)
    result = []
    rng = random.Random(seed)
    for label in GRADES:
        keys = sorted(by_class[label])
        if len(keys) < 3:
            raise ValueError(f"Grade {label} needs at least 3 distinct groups for a three-way split")
        rng.shuffle(keys)
        n_val = max(1, math.floor(len(keys) * 0.15 + 0.5))
        n_test = max(1, math.floor(len(keys) * 0.15 + 0.5))
        for index, key in enumerate(keys):
            split = "validation" if index < n_val else "test" if index < n_val + n_test else "train"
            for record in grouped[key]:
                result.append({**record, "split": split, "duplicate_group": key,
                               "split_status": "PROVISIONAL_NOT_FROZEN"})
    return sorted(result, key=lambda r: r["uid"])


def write_csv(path, rows, fields):
    with Path(path).open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def prepare(kind, root, output, make_split=False, workers=2):
    root, output = Path(root).resolve(), Path(output).resolve()
    if output == root or root in output.parents or output in root.parents:
        raise ValueError("Output directory must be separate from the source tree")
    if output.exists() and any(output.iterdir()):
        raise ValueError("Choose a new empty output directory; existing audits are preserved")
    if make_split and kind != "aptos":
        raise ValueError("Do not re-split IDRiD official train/test")
    records, provenance, extras = load_source(kind, root)
    output.mkdir(parents=True, exist_ok=True)
    audited = []
    with ThreadPoolExecutor(max_workers=workers) as executor:
        for count, record in enumerate(executor.map(audit_image, records), 1):
            audited.append(record)
            if count % 100 == 0:
                print(f"Audited {count}/{len(records)} images", flush=True)
    exact, collisions, near = compare_records(audited)
    fields = list(audited[0])
    write_csv(output / "manifest.csv", audited, fields)
    write_csv(output / "exact_duplicates.csv", exact,
              ["pixel_sha256", "uids", "count", "labels", "label_conflict", "source_splits"])
    write_csv(output / "filename_collisions.csv", collisions, ["image_id", "uids", "labels", "same_pixels"])
    write_csv(output / "near_duplicate_candidates.csv", near,
              ["uid_a", "uid_b", "phash_distance", "label_a", "label_b", "source_split_a", "source_split_b", "decision"])
    issues = [r for r in audited if r["read_status"] != "ok" or r["flags"]]
    write_csv(output / "image_review.csv", issues, ["uid", "path", "read_status", "flags", "error"])
    summary = {"dataset": kind, "source_root": str(root), "label_files": provenance,
               "images": len(audited), "readable": sum(r["read_status"] == "ok" for r in audited),
               "counts_by_grade": dict(sorted(Counter(r["label"] for r in audited).items())),
               "counts_by_source_split": {}, "exact_duplicate_groups": len(exact),
               "conflicting_exact_duplicate_groups": sum(g["label_conflict"] for g in exact),
               "filename_collision_groups": len(collisions), "near_duplicate_candidates": len(near),
               "heuristic_quality_review_images": sum(bool(r["flags"]) for r in audited),
               "unlabelled_extra_images": extras, "patient_disjointness": "not_established",
               "quality_note": "Heuristic flags are not a clinical gradability assessment; nothing is auto-excluded.",
               "phash_note": "63 non-DC bits, Hamming <=4; candidates need review and do not prove duplicate identity.",
               "split_status": "official_sources_preserved_no_new_split" if kind == "idrid" else "not_requested",
               "script_sha256": file_hash(Path(__file__)),
               "library_versions": {"python": sys.version.split()[0], "Pillow": Image.__version__, "numpy": np.__version__}}
    for split in sorted({r["source_split"] for r in audited}):
        summary["counts_by_source_split"][split] = dict(sorted(Counter(r["label"] for r in audited if r["source_split"] == split).items()))
    if make_split:
        try:
            assigned = provisional_split(audited)
            write_csv(output / "provisional_split.csv", assigned, fields + ["split", "duplicate_group", "split_status"])
            summary["split_status"] = "PROVISIONAL_REVIEW_NEAR_DUPLICATES_QUALITY_AND_PATIENT_LIMITATIONS_BEFORE_FREEZING"
            summary["split_seed"] = 42
            summary["split_counts"] = dict(Counter(r["split"] for r in assigned))
            summary["split_method"] = "70/15/15 targets by exact-pixel groups within each grade; actual image ratios may differ"
        except ValueError as exc:
            summary["split_status"] = "BLOCKED"
            summary["split_error"] = str(exc)
    summary["output_hashes"] = {p.name: file_hash(p) for p in sorted(output.glob("*.csv"))}
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=["aptos", "idrid"], required=True)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--make-split", action="store_true")
    parser.add_argument("--workers", type=int, default=2)
    args = parser.parse_args()
    if args.workers < 1 or args.workers > 8:
        parser.error("Use 1..8 workers to bound image-decode memory use")
    summary = prepare(args.dataset, args.root, args.output, args.make_split, args.workers)
    print(json.dumps({k: summary[k] for k in ("dataset", "images", "readable", "counts_by_grade", "exact_duplicate_groups", "filename_collision_groups", "near_duplicate_candidates", "split_status")}, indent=2))
    if summary["split_status"] == "BLOCKED" or summary["readable"] != summary["images"]:
        raise SystemExit(2)

from __future__ import annotations

import argparse
import json
import os
import re
import struct
import subprocess
import sys
from collections import Counter
from pathlib import Path
from urllib.parse import unquote, urlsplit


ROOT = Path(__file__).resolve().parents[1]


def command_escape(text: object, *, parameter: bool = False) -> str:
    escaped = str(text).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    if parameter:
        escaped = escaped.replace(":", "%3A").replace(",", "%2C")
    return escaped


def annotation(level: str, path: Path, title: str, message: str) -> None:
    rel_path = path.relative_to(ROOT).as_posix() if path.is_absolute() else path.as_posix()
    print(
        f"::{level} file={command_escape(rel_path, parameter=True)},"
        f"title={command_escape(title, parameter=True)}::{command_escape(message)}"
    )


def discover_scenes() -> list[Path]:
    scenes_root = ROOT / "scenes"
    return sorted(path for path in scenes_root.iterdir() if path.is_dir() and (path / "README.md").is_file())


def expected_assets(scene_dir: Path) -> list[Path]:
    base = scene_dir.name.replace("-", "_")
    gltf_dir = scene_dir / "gltf"
    single_glb = gltf_dir / f"{base}.glb"
    if single_glb.is_file():
        return [single_glb, gltf_dir / "conversion.yaml"]
    return [
        gltf_dir / f"{base}_core.gltf",
        gltf_dir / f"{base}_extended.gltf",
        gltf_dir / f"{base}.bin",
        gltf_dir / "conversion.yaml",
    ]


def checked_resources(gltf_path: Path, *, allow_pointers=False) -> tuple[set[Path], bool]:
    """Return all external files and whether any are intentionally unfetched LFS pointers."""
    doc = json.loads(gltf_path.read_text(encoding="utf-8"))
    folder = gltf_path.parent.resolve()
    files = set()
    has_pointers = False
    for key, kind in (("buffers", "buffer"), ("images", "texture")):
        for item in doc.get(key, []):
            uri = item.get("uri", "")
            if not uri or uri.startswith("data:"):
                continue
            parsed = urlsplit(uri)
            relative = Path(unquote(parsed.path))
            path = gltf_path.parent / relative
            if (parsed.scheme or parsed.netloc or relative.anchor or ".." in relative.parts
                    or not path.resolve().is_relative_to(folder)):
                raise ValueError(f"asset outside glTF folder: {uri}")
            if check_resource(path, kind, item.get("byteLength"), allow_pointer=allow_pointers):
                has_pointers = True
            files.add(path)
    return files, has_pointers


def check_resource(path: Path, kind: str, expected_size: int | None = None, *, allow_pointer=False) -> bool:
    """Check a local resource. Return True only for a valid, intentionally unfetched LFS pointer."""
    if not path.is_file():
        raise ValueError(f"missing {kind}: {path}")
    size = path.stat().st_size
    with path.open("rb") as file:
        header = file.read(1024)
    pointer = header.startswith(b"version https://git-lfs")
    if pointer:
        if not allow_pointer:
            raise ValueError(f"{kind} is a Git LFS pointer: {path}")
        match = re.fullmatch(rb"version https://git-lfs\.github\.com/spec/v1\noid sha256:[0-9a-f]{64}\nsize (\d+)\n?", header)
        if not match or size != len(header):
            raise ValueError(f"invalid LFS pointer: {path}")
        size = int(match[1])
    if size == 0 or (expected_size is not None and size != expected_size):
        raise ValueError(f"unexpected {kind} size ({size} bytes): {path}")
    if path.suffix.lower() == ".ktx2" and not pointer:
        # The pinned Khronos validator cannot inspect KTX2. Check the header and mip ranges here.
        if len(header) < 80 or header[:12] != b"\xabKTX 20\xbb\r\n\x1a\n":
            raise ValueError(f"invalid KTX2 header: {path}")
        levels = struct.unpack_from("<I", header, 40)[0]
        if not 1 <= levels <= 32 or 80 + levels * 24 > len(header):
            raise ValueError(f"invalid KTX2 level index: {path}")
        for i in range(levels):
            offset, length, _ = struct.unpack_from("<QQQ", header, 80 + 24 * i)
            if offset < 80 + levels * 24 or not length or offset + length > size:
                raise ValueError(f"invalid KTX2 mip level {i}: {path}")
    return pointer


def run_validator(validator: str, gltf_path: Path, *, resources: bool = True) -> tuple[dict | None, str]:
    command = [
        validator,
        "--stdout",
        "--validate-resources" if resources else "--no-validate-resources",
        "--no-write-timestamp",
        "--no-absolute-path",
        str(gltf_path),
    ]
    result = subprocess.run(command, cwd=ROOT, text=True, capture_output=True)
    try:
        return json.loads(result.stdout), result.stderr
    except json.JSONDecodeError:
        return None, result.stderr or result.stdout


def write_report(report_dir: Path | None, scene_id: str, gltf_path: Path, report: dict) -> None:
    if report_dir is None:
        return
    scene_report_dir = report_dir / scene_id
    scene_report_dir.mkdir(parents=True, exist_ok=True)
    report_path = scene_report_dir / f"{gltf_path.stem}.report.json"
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")


def issue_counts(report: dict | None) -> tuple[int, int, int, int]:
    if report is None:
        return 1, 0, 0, 0
    issues = report.get("issues", {})
    return (
        int(issues.get("numErrors", 0)),
        int(issues.get("numWarnings", 0)),
        int(issues.get("numInfos", 0)),
        int(issues.get("numHints", 0)),
    )


def summarize(rows: list[dict], missing: list[Path]) -> str:
    total_errors = sum(row["errors"] for row in rows) + len(missing)
    total_warnings = sum(row["warnings"] for row in rows)
    total_infos = sum(row["infos"] for row in rows)
    total_hints = sum(row["hints"] for row in rows)

    lines = [
        "## glTF Validation",
        "",
        f"Validated {len(rows)} glTF files across {len({row['scene'] for row in rows})} scenes.",
        "",
        f"Errors: {total_errors}  ",
        f"Warnings: {total_warnings}  ",
        f"Infos: {total_infos}  ",
        f"Hints: {total_hints}",
        "",
        "| Scene | Variant | Checks | Errors | Warnings | Infos | Hints |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append(
            f"| `{row['scene']}` | `{row['variant']}` | {row['checks']} | {row['errors']} | "
            f"{row['warnings']} | {row['infos']} | {row['hints']} |"
        )
    if missing:
        lines.extend(["", "### Missing Expected Files", ""])
        lines.extend(f"- `{path.relative_to(ROOT).as_posix()}`" for path in missing)
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate committed glTF scene outputs.")
    parser.add_argument("--validator", default="gltf_validator", help="Path to the Khronos glTF Validator CLI.")
    parser.add_argument("--report-dir", type=Path, help="Directory for full JSON validator reports.")
    parser.add_argument("--fail-on", choices=("errors", "warnings"), default="errors")
    parser.add_argument("--max-annotations", type=int, default=50)
    parser.add_argument("--allow-lfs-pointers", nargs="+", default=[], metavar="SCENE",
                        help="Check JSON and LFS metadata for listed scenes when resources were intentionally omitted.")
    args = parser.parse_args()

    if args.report_dir is not None and not args.report_dir.is_absolute():
        args.report_dir = ROOT / args.report_dir

    rows: list[dict] = []
    missing: list[Path] = []
    annotations_left = args.max_annotations

    for scene_dir in discover_scenes():
        assets = expected_assets(scene_dir)
        for path in assets:
            if not path.is_file():
                missing.append(path)
                annotation("error", path, "Missing glTF scene asset", "Expected generated scene output is missing.")

        for gltf_path in (path for path in assets if path.suffix in {".gltf", ".glb"}):
            if not gltf_path.is_file():
                continue
            has_pointers = False
            try:
                if gltf_path.suffix == ".gltf":
                    _, has_pointers = checked_resources(gltf_path, allow_pointers=scene_dir.name in args.allow_lfs_pointers)
                else:
                    check_resource(gltf_path, "GLB")
            except (OSError, ValueError) as exc:
                checks, report, stderr = "Resource check failed", None, str(exc)
            else:
                checks = "JSON + LFS metadata" if has_pointers else "Full"
                try:
                    report, stderr = run_validator(args.validator, gltf_path, resources=not has_pointers)
                except FileNotFoundError:
                    print(f"error: validator executable not found: {args.validator}", file=sys.stderr)
                    return 2

            errors, warnings, infos, hints = issue_counts(report)
            rows.append(
                {
                    "scene": scene_dir.name,
                    "checks": checks,
                    "variant": "single"
                    if gltf_path.suffix == ".glb"
                    else "core" if gltf_path.name.endswith("_core.gltf") else "extended",
                    "errors": errors,
                    "warnings": warnings,
                    "infos": infos,
                    "hints": hints,
                }
            )

            if report is not None:
                write_report(args.report_dir, scene_dir.name, gltf_path, report)
                # One KTX2 warning can recur for every texture. Keep every occurrence in the JSON report.
                issues = Counter(
                    (issue["severity"], issue.get("code", "glTF Validator"), issue.get("message", ""))
                    for issue in report.get("issues", {}).get("messages", []) if issue.get("severity") in (0, 1)
                )
                for (severity, code, message), count in issues.items():
                    if annotations_left <= 0:
                        break
                    level = "error" if severity == 0 else "warning"
                    annotation(level, gltf_path, code, message + (f" ({count} occurrences)" if count > 1 else ""))
                    annotations_left -= 1
            else:
                annotation("error", gltf_path, "glTF Validator failed", stderr.strip() or "Validator produced no JSON report.")

    summary = summarize(rows, missing)
    print(summary)
    step_summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if step_summary:
        with open(step_summary, "a", encoding="utf-8", newline="\n") as file:
            file.write(summary)

    errors = sum(row["errors"] for row in rows) + len(missing)
    warnings = sum(row["warnings"] for row in rows)
    if errors or (args.fail_on == "warnings" and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Extract text indexes and page/slide images from learning sources.

PDF rendering uses optional poppler tools. PPTX slide rendering uses
LibreOffice/soffice through Python UNO and exports slides directly to PNG.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET


IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp", ".tif", ".tiff", ".bmp"}
SUPPORTED_EXTENSIONS = {".pdf", ".pptx", ".ppt"} | IMAGE_EXTENSIONS


def slugify(value: str) -> str:
    value = re.sub(r"[^\w.-]+", "-", value.strip(), flags=re.UNICODE)
    value = re.sub(r"-+", "-", value).strip("-._")
    return value or "source"


def relative(path: Path, base: Path) -> str:
    try:
        return str(path.relative_to(base))
    except ValueError:
        return str(path)


def run_command(command: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=False,
    )


def clean_matching(directory: Path, pattern: str) -> None:
    if not directory.exists():
        return
    for path in directory.glob(pattern):
        if path.is_file():
            path.unlink()


def render_pdf_pages(
    path: Path,
    pages_dir: Path,
    out_dir: Path,
    warnings: list[str],
    *,
    prefix: str = "page",
    dpi: int = 180,
) -> list[str]:
    pages_dir.mkdir(parents=True, exist_ok=True)
    if not shutil.which("pdftoppm"):
        warnings.append("pdftoppm not found; PDF page PNGs were not rendered.")
        return []

    clean_matching(pages_dir, f"{prefix}-*.png")
    result = run_command(["pdftoppm", "-r", str(dpi), "-png", str(path), str(pages_dir / prefix)])
    if result.returncode != 0:
        warnings.append(f"pdftoppm failed: {result.stderr.strip() or result.stdout.strip()}")
        return []

    rendered = sorted_numbered(
        [str(p) for p in pages_dir.glob(f"{prefix}-*.png")],
        rf"{re.escape(prefix)}-(\d+)\.png$",
    )
    normalized: list[Path] = []
    temp_paths: list[tuple[Path, Path]] = []
    for index, rendered_path in enumerate(rendered, start=1):
        source = Path(rendered_path)
        target = pages_dir / f"{prefix}-{index:03d}.png"
        if source == target:
            normalized.append(target)
            continue
        temporary = pages_dir / f".{prefix}-{index:03d}.tmp.png"
        source.rename(temporary)
        temp_paths.append((temporary, target))
    for temporary, target in temp_paths:
        temporary.rename(target)
        normalized.append(target)

    return [relative(path, out_dir) for path in sorted(normalized)]


def office_binary() -> str | None:
    return shutil.which("soffice") or shutil.which("libreoffice")


def uno_file_url(path: Path) -> str:
    return path.resolve().as_uri()


def free_tcp_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def render_pptx_slides_direct(
    path: Path,
    pages_dir: Path,
    out_dir: Path,
    warnings: list[str],
    *,
    prefix: str = "slide",
) -> list[str]:
    office = office_binary()
    if not office:
        warnings.append("LibreOffice/soffice not found; PPTX slide PNGs were not rendered.")
        return []

    try:
        import uno  # type: ignore
        from com.sun.star.beans import PropertyValue  # type: ignore
        from com.sun.star.connection import NoConnectException  # type: ignore
    except ImportError:
        warnings.append("python3-uno not found; install python3-uno to render PPTX slides directly to PNG.")
        return []

    def prop(name: str, value: object) -> object:
        item = PropertyValue()
        item.Name = name
        item.Value = value
        return item

    pages_dir.mkdir(parents=True, exist_ok=True)
    clean_matching(pages_dir, f"{prefix}-*.png")
    try:
        port = free_tcp_port()
    except OSError as exc:
        warnings.append(
            "Local UNO socket was blocked; rerun extraction with permission to use a local "
            f"LibreOffice socket for direct PPTX rendering. Details: {exc}"
        )
        return []

    with tempfile.TemporaryDirectory(prefix="science-course-author-lo-") as profile:
        profile_path = Path(profile)
        for child in ("cache", "config", "runtime"):
            (profile_path / child).mkdir(exist_ok=True)
        os.chmod(profile_path / "runtime", 0o700)
        env = os.environ.copy()
        env.update(
            {
                "HOME": str(profile_path),
                "XDG_CACHE_HOME": str(profile_path / "cache"),
                "XDG_CONFIG_HOME": str(profile_path / "config"),
                "XDG_RUNTIME_DIR": str(profile_path / "runtime"),
                "SAL_USE_VCLPLUGIN": "svp",
            }
        )
        accept = f"socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext"
        proc = subprocess.Popen(
            [
                office,
                "--headless",
                "--invisible",
                "--norestore",
                "--nodefault",
                "--nofirststartwizard",
                f"--accept={accept}",
                f"-env:UserInstallation={uno_file_url(Path(profile))}",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            env=env,
        )
        try:
            local_ctx = uno.getComponentContext()
            resolver = local_ctx.ServiceManager.createInstanceWithContext(
                "com.sun.star.bridge.UnoUrlResolver",
                local_ctx,
            )
            ctx = None
            last_error: Exception | None = None
            for _ in range(80):
                try:
                    ctx = resolver.resolve(f"uno:socket,host=127.0.0.1,port={port};urp;StarOffice.ComponentContext")
                    break
                except NoConnectException as exc:
                    last_error = exc
                    if proc.poll() is not None:
                        break
                    time.sleep(0.1)
            if ctx is None:
                stdout, stderr = proc.communicate(timeout=2) if proc.poll() is not None else ("", "")
                warnings.append(
                    "Could not connect to LibreOffice UNO socket for direct PPTX rendering: "
                    f"{last_error or stderr.strip() or stdout.strip()}"
                )
                return []

            smgr = ctx.ServiceManager
            desktop = smgr.createInstanceWithContext("com.sun.star.frame.Desktop", ctx)
            document = desktop.loadComponentFromURL(
                uno_file_url(path),
                "_blank",
                0,
                (prop("Hidden", True), prop("ReadOnly", True)),
            )
            if document is None:
                warnings.append("LibreOffice could not open PPTX for direct slide rendering.")
                return []

            rendered: list[Path] = []
            try:
                draw_pages = document.getDrawPages()
                exporter = smgr.createInstanceWithContext("com.sun.star.drawing.GraphicExportFilter", ctx)
                for index in range(draw_pages.getCount()):
                    slide = draw_pages.getByIndex(index)
                    output = pages_dir / f"{prefix}-{index + 1:03d}.png"
                    exporter.setSourceDocument(slide)
                    ok = exporter.filter((prop("URL", uno_file_url(output)), prop("MediaType", "image/png")))
                    if ok and output.exists():
                        rendered.append(output)
                    else:
                        warnings.append(f"LibreOffice did not render slide {index + 1} to PNG.")
            finally:
                try:
                    document.close(True)
                except Exception:
                    document.dispose()
            return [relative(item, out_dir) for item in rendered]
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()


def sorted_numbered(paths: list[str], pattern: str) -> list[str]:
    regex = re.compile(pattern)

    def key(path: str) -> tuple[int, str]:
        match = regex.search(path)
        return (int(match.group(1)) if match else 0, path)

    return sorted(paths, key=key)


def find_sources(root: Path, out_dir: Path, max_depth: int) -> list[Path]:
    root = root.resolve()
    out_dir = out_dir.resolve()
    sources: list[Path] = []
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        resolved = path.resolve()
        if resolved == out_dir or out_dir in resolved.parents:
            continue
        if path.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue
        depth = len(path.relative_to(root).parts) - 1
        if depth <= max_depth:
            sources.append(path)
    return sorted(sources)


def extract_pdf(path: Path, out_dir: Path, *, render_pages: bool, render_dpi: int) -> dict:
    doc_dir = out_dir / slugify(path.stem)
    doc_dir.mkdir(parents=True, exist_ok=True)
    artifact = {
        "type": "pdf",
        "source": str(path),
        "text": None,
        "pages_estimated": None,
        "text_characters": 0,
        "page_images": [],
        "warnings": [],
    }

    if shutil.which("pdftotext"):
        text_path = doc_dir / "text.txt"
        result = run_command(["pdftotext", "-layout", "-enc", "UTF-8", str(path), str(text_path)])
        if result.returncode == 0 and text_path.exists():
            raw_text = text_path.read_text(encoding="utf-8", errors="replace")
            artifact["pages_estimated"] = len([page for page in raw_text.split("\f") if page.strip()])
            cleaned = raw_text.replace("\f", "\n\n--- page break ---\n\n")
            text_path.write_text(cleaned, encoding="utf-8")
            artifact["text"] = relative(text_path, out_dir)
            artifact["text_characters"] = len(cleaned.strip())
            if artifact["text_characters"] < 80:
                artifact["warnings"].append("Very little extractable text; this PDF may be scanned or image-heavy.")
        else:
            artifact["warnings"].append(f"pdftotext failed: {result.stderr.strip() or result.stdout.strip()}")
    else:
        artifact["warnings"].append("pdftotext not found; PDF text was not extracted.")

    if render_pages:
        artifact["page_images"] = render_pdf_pages(
            path,
            doc_dir / "pages",
            out_dir,
            artifact["warnings"],
            prefix="page",
            dpi=render_dpi,
        )

    return artifact


def xml_text(xml_bytes: bytes) -> str:
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError:
        return ""
    chunks: list[str] = []
    for element in root.iter():
        if element.tag.endswith("}t") or element.tag == "t":
            if element.text:
                chunks.append(element.text)
    return "\n".join(chunk.strip() for chunk in chunks if chunk.strip())


def extract_pptx(path: Path, out_dir: Path, *, render_pages: bool, render_dpi: int) -> dict:
    doc_dir = out_dir / slugify(path.stem)
    slides_dir = doc_dir / "slides"
    slides_dir.mkdir(parents=True, exist_ok=True)
    artifact = {
        "type": "pptx",
        "source": str(path),
        "slides": [],
        "notes": [],
        "page_images": [],
        "text_characters": 0,
        "warnings": [],
    }

    try:
        with zipfile.ZipFile(path) as archive:
            names = archive.namelist()
            slide_names = sorted_numbered(
                [name for name in names if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)],
                r"slide(\d+)\.xml",
            )
            for slide_name in slide_names:
                slide_number = int(re.search(r"slide(\d+)\.xml", slide_name).group(1))
                text = xml_text(archive.read(slide_name))
                text_path = slides_dir / f"slide-{slide_number:03d}.txt"
                text_path.write_text(text, encoding="utf-8")
                artifact["slides"].append(
                    {
                        "slide": slide_number,
                        "text": relative(text_path, out_dir),
                        "text_characters": len(text),
                    }
                )
                artifact["text_characters"] += len(text)

            note_names = sorted_numbered(
                [name for name in names if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml", name)],
                r"notesSlide(\d+)\.xml",
            )
            for note_name in note_names:
                note_number = int(re.search(r"notesSlide(\d+)\.xml", note_name).group(1))
                text = xml_text(archive.read(note_name))
                if not text:
                    continue
                note_path = slides_dir / f"notes-{note_number:03d}.txt"
                note_path.write_text(text, encoding="utf-8")
                artifact["notes"].append(
                    {
                        "note": note_number,
                        "text": relative(note_path, out_dir),
                        "text_characters": len(text),
                    }
                )
                artifact["text_characters"] += len(text)
    except zipfile.BadZipFile:
        artifact["warnings"].append("Invalid PPTX zip structure; file could not be parsed.")

    if not artifact["slides"]:
        artifact["warnings"].append("No slides were found in the PPTX.")
    if artifact["text_characters"] < 80:
        artifact["warnings"].append("Very little slide text extracted; inspect rendered page images or notes manually.")

    if render_pages:
        artifact["page_images"] = render_pptx_slides_direct(
            path,
            doc_dir / "pages",
            out_dir,
            artifact["warnings"],
            prefix="slide",
        )

    return artifact


def extract_image(path: Path, out_dir: Path) -> dict:
    doc_dir = out_dir / slugify(path.stem)
    pages_dir = doc_dir / "pages"
    pages_dir.mkdir(parents=True, exist_ok=True)
    copied = pages_dir / f"page-001{path.suffix.lower()}"
    shutil.copy2(path, copied)
    artifact = {
        "type": "image",
        "source": str(path),
        "text": None,
        "ocr_language": None,
        "text_characters": 0,
        "page_images": [relative(copied, out_dir)],
        "warnings": [],
    }

    if not shutil.which("tesseract"):
        artifact["warnings"].append("tesseract not found; image OCR was not attempted. Visually inspect this image.")
        return artifact

    output_base = doc_dir / "ocr"
    text_path = doc_dir / "ocr.txt"
    errors: list[str] = []
    for language in ("chi_sim+eng", "eng"):
        result = run_command(["tesseract", str(copied), str(output_base), "-l", language])
        if result.returncode == 0 and text_path.exists():
            text = text_path.read_text(encoding="utf-8", errors="replace")
            artifact["text"] = relative(text_path, out_dir)
            artifact["ocr_language"] = language
            artifact["text_characters"] = len(text.strip())
            if artifact["text_characters"] < 20:
                artifact["warnings"].append("Very little OCR text; treat this as image/handwriting-heavy and inspect manually.")
            else:
                artifact["warnings"].append("OCR text is a draft transcript; visually verify all formulas, numbers, and handwriting.")
            return artifact
        errors.append(f"{language}: {result.stderr.strip() or result.stdout.strip()}")

    artifact["warnings"].append("tesseract OCR failed; visually inspect this image. " + " | ".join(errors))
    return artifact


def unsupported_ppt(path: Path) -> dict:
    return {
        "type": "ppt",
        "source": str(path),
        "warnings": [
            "Legacy .ppt is binary and is not parsed by this script. Convert it to .pptx or PDF, then rerun extraction."
        ],
    }


def write_markdown_report(manifest: dict, out_dir: Path) -> None:
    lines = [
        "# Source Manifest",
        "",
        f"- Root: `{manifest['root']}`",
        f"- Files found: {len(manifest['files'])}",
        "",
    ]
    for index, item in enumerate(manifest["files"], start=1):
        lines.extend(
            [
                f"## {index}. {Path(item['source']).name}",
                "",
                f"- Type: `{item['type']}`",
                f"- Source: `{item['source']}`",
            ]
        )
        if item.get("text"):
            lines.append(f"- Text: `{item['text']}`")
        if item.get("pages_estimated") is not None:
            lines.append(f"- Estimated pages: {item['pages_estimated']}")
        if item.get("page_images"):
            lines.append(f"- Page/slide PNGs rendered: {len(item['page_images'])}")
        if item.get("slides"):
            lines.append(f"- Slides extracted: {len(item['slides'])}")
        if item.get("notes"):
            lines.append(f"- Notes extracted: {len(item['notes'])}")
        if item.get("text_characters") is not None:
            lines.append(f"- Extracted text characters: {item['text_characters']}")
        for warning in item.get("warnings", []):
            lines.append(f"- Warning: {warning}")
        lines.append("")
    (out_dir / "source-manifest.md").write_text("\n".join(lines), encoding="utf-8")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Extract PDF/PPTX/image text indexes and page images for learning notes.")
    parser.add_argument("root", nargs="?", default=".", help="Folder to scan for PDF/PPTX/PPT/image files.")
    parser.add_argument("--out", default=".learning_sources", help="Output folder for extracted artifacts.")
    parser.add_argument("--max-depth", type=int, default=2, help="Maximum source-file search depth from root.")
    parser.add_argument("--no-render-pages", action="store_true", help="Skip PDF/PPTX page PNG rendering.")
    parser.add_argument("--render-dpi", type=int, default=180, help="DPI for rendered PDF page PNGs.")
    args = parser.parse_args(argv)

    root = Path(args.root).expanduser().resolve()
    out_dir = Path(args.out).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest = {
        "root": str(root),
        "output": str(out_dir),
        "generated_by": "science-course-author/scripts/extract_learning_sources.py",
        "files": [],
    }

    for source in find_sources(root, out_dir, args.max_depth):
        suffix = source.suffix.lower()
        if suffix == ".pdf":
            artifact = extract_pdf(source, out_dir, render_pages=not args.no_render_pages, render_dpi=args.render_dpi)
        elif suffix == ".pptx":
            artifact = extract_pptx(source, out_dir, render_pages=not args.no_render_pages, render_dpi=args.render_dpi)
        elif suffix in IMAGE_EXTENSIONS:
            artifact = extract_image(source, out_dir)
        else:
            artifact = unsupported_ppt(source)
        manifest["files"].append(artifact)

    manifest_path = out_dir / "source-manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    write_markdown_report(manifest, out_dir)

    print(f"Found {len(manifest['files'])} source file(s).")
    print(f"Wrote {manifest_path}")
    print(f"Wrote {out_dir / 'source-manifest.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

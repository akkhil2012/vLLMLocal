"""
Utility script to generate a lightweight PDF overview of the vLLM repository
without external dependencies. The script reads the Markdown summary at
`docs/repo_overview.md`, converts it to wrapped text lines, and writes a
minimal PDF to `docs/repo_overview.pdf`.
"""
from __future__ import annotations

from pathlib import Path
from typing import List

ROOT = Path(__file__).resolve().parents[1]
INPUT_MD = ROOT / "docs" / "repo_overview.md"
OUTPUT_PDF = ROOT / "docs" / "repo_overview.pdf"


def escape_pdf_text(text: str) -> str:
    """Escape characters that have special meaning in PDF text streams."""
    return text.replace("\\", r"\\\\").replace("(", r"\(").replace(")", r"\)")


def wrap_line(text: str, width: int = 90) -> List[str]:
    """Wrap a line of text to the given character width."""
    words = text.split()
    if not words:
        return [""]

    lines = []
    current = words[0]
    for word in words[1:]:
        if len(current) + 1 + len(word) <= width:
            current += " " + word
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def markdown_to_lines(markdown_text: str) -> List[str]:
    """Convert a small subset of Markdown into printable text lines."""
    lines: List[str] = []
    for raw_line in markdown_text.splitlines():
        line = raw_line.rstrip()
        if not line:
            lines.append("")
            continue

        if line.startswith("#"):
            level = len(line) - len(line.lstrip("#"))
            title = line[level:].strip()
            prefix = "" if level == 1 else "- " if level == 2 else "  - "
            lines.append(f"{prefix}{title.upper()}")
            continue

        if line.startswith("- "):
            content = line[2:].strip()
            wrapped = wrap_line(f"- {content}")
            lines.extend(wrapped)
            continue

        if line[0].isdigit() and line[1:3] == ". ":
            number, remainder = line.split(". ", 1)
            wrapped = wrap_line(f"{number}. {remainder}")
            lines.extend(wrapped)
            continue

        lines.extend(wrap_line(line))
    return lines


def build_content_stream(lines: List[str], leading: int = 16, start_y: int = 760) -> str:
    """Construct the PDF content stream for a single page."""
    content_ops = ["BT", "/F1 12 Tf", f"1 0 0 1 72 {start_y} Tm", f"{leading} TL"]
    for line in lines:
        if line == "":
            content_ops.append("T*")
            continue
        content_ops.append(f"({escape_pdf_text(line)}) Tj")
        content_ops.append("T*")
    content_ops.append("ET")
    return "\n".join(content_ops) + "\n"


def add_object(objects: List[str], content: str | None) -> int:
    """Append an object to the PDF object list and return its number."""
    objects.append(content or "")
    return len(objects)


def write_pdf(pages: List[List[str]], output_path: Path) -> None:
    """Serialize pages into a minimal multi-page PDF file."""
    objects: List[str] = []

    pages_obj_num = add_object(objects, None)  # placeholder for /Pages
    font_obj_num = add_object(
        objects, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"
    )

    page_nums = []
    for page_lines in pages:
        stream = build_content_stream(page_lines)
        content_obj_num = add_object(
            objects, f"<< /Length {len(stream.encode('latin-1'))} >>\nstream\n{stream}endstream"
        )
        page_obj_num = add_object(
            objects,
            "<< /Type /Page /Parent {parent} 0 R /MediaBox [0 0 612 792] "
            "/Resources << /Font << /F1 {font} 0 R >> >> /Contents {content} 0 R >>".format(
                parent=pages_obj_num, font=font_obj_num, content=content_obj_num
            ),
        )
        page_nums.append(page_obj_num)

    objects[pages_obj_num - 1] = "<< /Type /Pages /Count {count} /Kids [{kids}] >>".format(
        count=len(page_nums), kids=" ".join(f"{num} 0 R" for num in page_nums)
    )
    catalog_obj_num = add_object(objects, f"<< /Type /Catalog /Pages {pages_obj_num} 0 R >>")

    # Build the final PDF bytes with xref table.
    pdf_parts = ["%PDF-1.4\n%ÿÿÿÿ\n"]
    offsets = []
    for idx, obj in enumerate(objects, start=1):
        offsets.append(sum(len(part.encode("latin-1")) for part in pdf_parts))
        pdf_parts.append(f"{idx} 0 obj\n{obj}\nendobj\n")

    xref_start = sum(len(part.encode("latin-1")) for part in pdf_parts)
    pdf_parts.append("xref\n0 {count}\n".format(count=len(objects) + 1))
    pdf_parts.append("0000000000 65535 f \n")
    for offset in offsets:
        pdf_parts.append(f"{offset:010} 00000 n \n")
    pdf_parts.append(
        "trailer\n<< /Size {size} /Root {root} 0 R >>\nstartxref\n{start}\n%%EOF\n".format(
            size=len(objects) + 1, root=catalog_obj_num, start=xref_start
        )
    )

    output_path.write_bytes("".join(pdf_parts).encode("latin-1"))


def chunk_pages(lines: List[str], max_lines: int = 40) -> List[List[str]]:
    """Split lines into pages with a maximum line count."""
    pages: List[List[str]] = []
    current: List[str] = []
    for line in lines:
        if len(current) >= max_lines:
            pages.append(current)
            current = []
        current.append(line)
    if current:
        pages.append(current)
    return pages


def main() -> None:
    markdown_text = INPUT_MD.read_text(encoding="utf-8")
    lines = markdown_to_lines(markdown_text)
    pages = chunk_pages(lines)
    OUTPUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    write_pdf(pages, OUTPUT_PDF)
    print(f"Wrote {len(pages)} page(s) to {OUTPUT_PDF}")


if __name__ == "__main__":
    main()

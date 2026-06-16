import logging
import re
from pathlib import Path

logger = logging.getLogger(__name__)


async def extract_text_from_file(file_path: str, mime_type: str) -> str:
    """Extract readable text from an uploaded file.

    PDF files must not be decoded as raw bytes. Doing so produces latin-1
    garbage that later gets sent to the AI as if it were resume text.
    """
    path = Path(file_path)
    if not path.exists():
        logger.warning("File not found: %s", file_path)
        return ""

    ext = path.suffix.lower()

    try:
        if mime_type == "application/pdf" or ext == ".pdf":
            return _extract_pdf_text(file_path)
        if mime_type.startswith("text/") or ext in (".txt", ".md", ".csv"):
            return await _extract_plain_text(file_path)
        if mime_type in (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ) or ext == ".docx":
            return _extract_docx_text(file_path)
        if ext == ".doc":
            return ""
        return await _extract_plain_text(file_path)
    except Exception as e:
        logger.error("Text extraction failed for %s: %s", file_path, e)
        return ""


async def _extract_plain_text(file_path: str) -> str:
    """Extract text from a plain text file."""
    import aiofiles

    for encoding in ("utf-8", "gbk", "utf-16", "latin-1"):
        try:
            async with aiofiles.open(file_path, "r", encoding=encoding) as f:
                return _clean_extracted_text(await f.read())
        except UnicodeDecodeError:
            continue

    return ""


def _extract_pdf_text(file_path: str) -> str:
    """Extract text from PDF with real PDF parsers, never raw byte decoding."""
    text = ""

    try:
        import pdfplumber

        with pdfplumber.open(file_path) as pdf:
            text = "\n".join((page.extract_text() or "") for page in pdf.pages)
    except Exception as e:
        logger.warning("pdfplumber extraction failed for %s: %s", file_path, e)

    if not _is_readable_text(text):
        try:
            from pypdf import PdfReader

            reader = PdfReader(file_path)
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        except Exception as e:
            logger.warning("pypdf extraction failed for %s: %s", file_path, e)

    return _clean_extracted_text(text) if _is_readable_text(text) else ""


def _extract_docx_text(file_path: str) -> str:
    """Extract text from DOCX file."""
    try:
        from zipfile import ZipFile
        import xml.etree.ElementTree as ET

        text_parts = []
        with ZipFile(file_path) as z:
            if "word/document.xml" in z.namelist():
                xml_content = z.read("word/document.xml")
                root = ET.fromstring(xml_content)
                for t in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"):
                    if t.text:
                        text_parts.append(t.text)

        return _clean_extracted_text("\n".join(text_parts))
    except Exception as e:
        logger.error("DOCX extraction failed: %s", e)
        return ""


def _clean_extracted_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = re.sub(r"[\x01-\x08\x0b\x0c\x0e-\x1f]", "", text)
    lines = [line.strip() for line in text.splitlines()]
    lines = [line for line in lines if line]

    # Some resume PDFs repeat internal object/hash tokens on nearly every line.
    cleaned_lines: list[str] = []
    hash_like = re.compile(r"^[A-Za-z0-9_-]{12,}$")
    for line in lines:
        has_cjk = any("\u4e00" <= ch <= "\u9fff" for ch in line)
        has_contact = bool(re.search(r"(@|\d{3,4}[- ]?\d{7,11}|\d{4}[./-]\d{1,2})", line))

        if hash_like.fullmatch(line):
            continue
        if len(line) <= 3 and re.fullmatch(r"[A-Za-z0-9_-]+", line):
            continue

        if has_cjk:
            line = re.sub(r"\b[A-Za-z0-9_-]{12,}\b", " ", line)
            line = re.sub(r"(?<![.@\w])[A-Za-z_-]{1,3}(?![.@\w])", " ", line)
            line = re.sub(r"\s{2,}", " ", line).strip()
        elif not has_contact:
            tokens = re.findall(r"[A-Za-z0-9_-]+", line)
            short_tokens = sum(1 for token in tokens if len(token) <= 3)
            if tokens and short_tokens / len(tokens) > 0.6:
                continue

        if not line:
            continue
        cleaned_lines.append(line)

    return "\n".join(cleaned_lines).strip()


def _is_readable_text(text: str) -> bool:
    if not text or len(text.strip()) < 30:
        return False

    sample = text[:4000]
    readable_chars = sum(
        1
        for ch in sample
        if ch.isalnum() or "\u4e00" <= ch <= "\u9fff" or ch.isspace() or ch in "，。；：、（）()/-+@._"
    )
    return readable_chars / max(len(sample), 1) > 0.65

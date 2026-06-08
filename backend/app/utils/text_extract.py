import logging
from pathlib import Path

logger = logging.getLogger(__name__)


async def extract_text_from_file(file_path: str, mime_type: str) -> str:
    """Extract text from uploaded file."""
    path = Path(file_path)
    if not path.exists():
        logger.warning(f"File not found: {file_path}")
        return ""

    ext = path.suffix.lower()

    try:
        if mime_type == "application/pdf" or ext == ".pdf":
            return await _extract_pdf_text(file_path)
        elif mime_type.startswith("text/") or ext in (".txt", ".md", ".csv"):
            return await _extract_plain_text(file_path)
        elif mime_type in (
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ) or ext == ".docx":
            return await _extract_docx_text(file_path)
        elif ext == ".doc":
            return await _extract_plain_text(file_path)
        else:
            # Fallback: try as plain text
            return await _extract_plain_text(file_path)
    except Exception as e:
        logger.error(f"Text extraction failed for {file_path}: {e}")
        return ""


async def _extract_plain_text(file_path: str) -> str:
    """Extract text from a plain text file."""
    try:
        import aiofiles
        async with aiofiles.open(file_path, "r", encoding="utf-8") as f:
            return await f.read()
    except UnicodeDecodeError:
        # Try other encodings
        try:
            import aiofiles
            async with aiofiles.open(file_path, "r", encoding="gbk") as f:
                return await f.read()
        except Exception:
            import aiofiles
            async with aiofiles.open(file_path, "r", encoding="latin-1") as f:
                return await f.read()


async def _extract_pdf_text(file_path: str) -> str:
    """Extract text from PDF file."""
    # Basic text extraction from PDF
    try:
        import aiofiles
        async with aiofiles.open(file_path, "rb") as f:
            content = await f.read()

        text_parts = []
        decoded = content.decode("latin-1")

        # Simple PDF text extraction between parentheses
        import re
        in_text = False
        for match in re.finditer(r'\((.*?)\)', decoded):
            text = match.group(1)
            if len(text) > 3 and any(c.isascii() and c.isalpha() for c in text):
                text_parts.append(text)

        return "\n".join(text_parts)
    except Exception as e:
        logger.error(f"PDF extraction failed: {e}")
        return ""


async def _extract_docx_text(file_path: str) -> str:
    """Extract text from DOCX file."""
    try:
        from zipfile import ZipFile
        import xml.etree.ElementTree as ET

        text_parts = []
        with ZipFile(file_path) as z:
            if "word/document.xml" in z.namelist():
                xml_content = z.read("word/document.xml")
                root = ET.fromstring(xml_content)
                ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                for t in root.iter("{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t"):
                    if t.text:
                        text_parts.append(t.text)

        return "\n".join(text_parts)
    except Exception as e:
        logger.error(f"DOCX extraction failed: {e}")
        return ""

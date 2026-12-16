# Read PDF link annotations so the A1 check can use URLs hidden behind link text.

import io

from pypdf import PdfReader

MAX_PAGES = 10  # Limit pages to bound processing time for unusually long PDFs.
MIN_TEXT_CHARACTERS = 200  # Treat very short extracted text as an unreadable scan.


class UnreadablePdf(Exception):

    def __init__(self, reason):
        super().__init__(reason)
        self.reason = reason


def _resolve(value):
    return value.get_object() if hasattr(value, "get_object") else value


def _page_links(page):
    for annotation in _resolve(page.get("/Annots")) or []:
        action = _resolve(_resolve(annotation).get("/A"))
        uri = _resolve(action.get("/URI")) if action else None
        if isinstance(uri, bytes):
            uri = uri.decode("latin-1")
        if isinstance(uri, str) and uri.strip():
            yield uri.strip()


def read_resume_pdf(data):
    if b"%PDF-" not in data[:1024]:
        raise UnreadablePdf("not_pdf")
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            try:
                if not reader.decrypt(""):
                    raise UnreadablePdf("no_text")
            except UnreadablePdf:
                raise
            except Exception as error:
                raise UnreadablePdf("no_text") from error
        pages = reader.pages[:MAX_PAGES]
        # Strip NUL characters because PostgreSQL text cannot store them.
        text = "\n".join(page.extract_text() or "" for page in pages).replace("\x00", "")
        links = list(dict.fromkeys(link for page in pages for link in _page_links(page)))
    except UnreadablePdf:
        raise
    except Exception as error:
        print(f"PDF could not be read: {type(error).__name__}")  # Log the error type without PDF contents.
        raise UnreadablePdf("not_pdf") from error

    if len(text.strip()) < MIN_TEXT_CHARACTERS:
        raise UnreadablePdf("no_text")
    return text, links
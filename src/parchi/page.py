"""Documents as pages. A page is known by the hash of its file, so recorded model
calls can be replayed without the image (public test images are not redistributed)."""

from __future__ import annotations

import hashlib
import io
import threading
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from PIL import Image, ImageOps, ImageStat

MAX_PAGES = 20
MAX_PIXELS = 60_000_000
HEIC_BRANDS = (b"heic", b"heix", b"heim", b"heis", b"hevc", b"hevx", b"mif1", b"msf1")
TOO_LARGE = "the image is too large to read safely (over 60 megapixels)"
MAX_BYTES = 40_000_000
PDF_LONG_SIDE = 2000
ZOOM_LONG_SIDE = 2400
IMAGE_FORMATS = ("PNG", "JPEG", "WEBP", "TIFF", "BMP", "GIF")     # no decoder that starts another program
_PDF_LOCK = threading.Lock()                # PDFium is not safe to call from two threads


class BadInput(ValueError):
    """The file cannot be used. The message is shown to the user as it is."""


@dataclass(frozen=True)
class ImageRef:
    """An image the model is shown: a whole page or a band of it, possibly enlarged."""

    sha: str
    page: int = 0
    box: tuple[float, float, float, float] | None = None   # fractions of the page
    scale: float = 1.0
    loader: Callable[[], Image.Image] | None = field(default=None, compare=False, repr=False)

    @property
    def key(self) -> str:
        box = "full" if self.box is None else ",".join(f"{v:.3f}" for v in self.box)
        return f"{self.sha}:{self.page}:{box}:x{self.scale:g}"

    def crop(self, box: tuple[float, float, float, float], scale: float) -> "ImageRef":
        return ImageRef(self.sha, self.page, tuple(round(v, 3) for v in box), scale, self.loader)

    def load(self) -> Image.Image:
        if self.loader is None:
            raise BadInput("this page image is not on disk, only its recorded answers are")
        im = self.loader()
        if self.box is not None:
            w, h = im.size
            x0, y0, x1, y1 = self.box
            im = im.crop((int(x0 * w), int(y0 * h), max(int(x1 * w), int(x0 * w) + 1),
                          max(int(y1 * h), int(y0 * h) + 1)))
        if self.scale != 1.0:
            w, h = im.size
            s = min(self.scale, max(1.0, ZOOM_LONG_SIDE / max(w, h)))
            im = im.resize((max(1, round(w * s)), max(1, round(h * s))), Image.LANCZOS)
        return im


@dataclass(frozen=True)
class Page:
    ref: ImageRef
    width: int
    height: int
    problem: str | None = None        # "blank" or "tiny": no point asking the model

    def meta(self) -> dict:
        return {"sha": self.ref.sha, "page": self.ref.page, "width": self.width,
                "height": self.height, "problem": self.problem}

    @classmethod
    def from_meta(cls, m: dict) -> "Page":
        return cls(ImageRef(m["sha"], m["page"]), m["width"], m["height"], m.get("problem"))


def page_problem(im: Image.Image) -> str | None:
    if min(im.size) < 32:
        return "tiny"
    grey = im.convert("L")
    grey.thumbnail((600, 600))
    median = ImageStat.Stat(grey).median[0]
    histogram = grey.histogram()
    ink = sum(n for level, n in enumerate(histogram) if abs(level - median) > 30)
    return "blank" if ink < 0.0005 * sum(histogram) else None


def _rgb(im: Image.Image) -> Image.Image:
    im = ImageOps.exif_transpose(im)
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        white = Image.new("RGBA", im.size, "white")
        im = Image.alpha_composite(white, im)
    return im.convert("RGB")


def _open_image(data: bytes) -> Image.Image:
    try:
        with warnings.catch_warnings():                 # our own size limit answers in plain words
            warnings.simplefilter("ignore", Image.DecompressionBombWarning)
            im = Image.open(io.BytesIO(data), formats=IMAGE_FORMATS)
        if im.width * im.height > MAX_PIXELS:
            raise BadInput(TOO_LARGE)
        im.load()
        return _rgb(im)
    except BadInput:
        raise
    except Image.DecompressionBombError as exc:
        raise BadInput(TOO_LARGE) from exc
    except Exception as exc:  # any decoder failure on a hostile file
        if data[4:8] == b"ftyp" and data[8:12] in HEIC_BRANDS:
            raise BadInput("this is a HEIC photo, the usual format of an iPhone. Save it as JPEG and try again.") from exc
        raise BadInput("this file is not an image or PDF that can be read") from exc


def _pdf_render(data: bytes, index: int) -> Image.Image:
    import pypdfium2 as pdfium

    with _PDF_LOCK:
        pdf = pdfium.PdfDocument(data)
        try:
            page = pdf[index]
            w, h = page.get_size()
            return page.render(scale=PDF_LONG_SIDE / max(w, h, 1)).to_pil().convert("RGB")
        finally:
            pdf.close()


def load_document(source: str | Path | bytes) -> list[Page]:
    """Image or PDF, path or bytes -> one Page per page."""
    if isinstance(source, bytes):
        data = source
    else:
        path = Path(source)
        if path.is_dir():
            raise BadInput(f"this is a folder, give one file: {path}")
        if not path.is_file():
            raise BadInput(f"no such file: {path}")
        if path.stat().st_size > MAX_BYTES:
            raise BadInput("the file is larger than 40 MB")
        data = path.read_bytes()
    if not data:
        raise BadInput("the file is empty")
    if len(data) > MAX_BYTES:
        raise BadInput("the file is larger than 40 MB")
    sha = hashlib.sha256(data).hexdigest()[:24]

    if data[:1024].lstrip().startswith(b"%PDF"):
        import pypdfium2 as pdfium

        try:
            with _PDF_LOCK:
                pdf = pdfium.PdfDocument(data)
                count = len(pdf)
                pdf.close()
        except Exception as exc:
            raise BadInput("this PDF cannot be opened (damaged or password protected)") from exc
        if count == 0:
            raise BadInput("the PDF has no pages")
        if count > MAX_PAGES:
            raise BadInput(f"the PDF has {count} pages; at most {MAX_PAGES} are read at once")
        pages = []
        for i in range(count):
            try:
                im = _pdf_render(data, i)
            except Exception as exc:
                raise BadInput(f"page {i + 1} of the PDF cannot be drawn") from exc
            ref = ImageRef(sha, i, loader=lambda i=i: _pdf_render(data, i))
            pages.append(Page(ref, im.width, im.height, page_problem(im)))
        return pages

    im = _open_image(data)
    ref = ImageRef(sha, 0, loader=lambda: _open_image(data))
    return [Page(ref, im.width, im.height, page_problem(im))]

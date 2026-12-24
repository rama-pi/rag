import hashlib
from pathlib import Path
import pdfplumber

from framework.base_classes import Loader
from framework.base_classes import Page

class PdfLoader(Loader, loader_type="pdf"):
    def __init__(self, loader_type: str):
        self.loader_type = loader_type
    def load(self, file_path: str | Path) -> tuple[list[Page], str, dict]:
        pages = []
        # open doc, parse and collect page attributes
        with pdfplumber.open(file_path) as pdf:
            # get doc metadata
            mdata = pdf.metadata
            # get pages
            for pg in pdf.pages:
                page = Page()
                # crop page before extracting from it
                crop_top = pg.height * 0.08
                crop_bottom = pg.height * 0.92
                clean_box = (0, crop_top, pg.width, crop_bottom)
                cropped_pg = pg.crop(clean_box)
                page.page_number    = cropped_pg.page_number
                page.width          = pg.width
                page.height         = pg.height
                page.rotation       = pg.rotation
                page.chars          = cropped_pg.chars
                page.words          = cropped_pg.extract_words()
                page.text           = cropped_pg.extract_text()
                page.tables         = cropped_pg.extract_tables()
                page.annotations    = pg.annots
                page.metadata       = mdata
                page.images         = []
                # extract images
                for img_meta in pg.images:
                    # pg.images is a list of image metadata dictionaries
                    # deal 1 image
                    # Crop the page view strictly down to the image boundarie
                    # fix images crossing pages or such
                    x0 = max(img_meta["x0"], pg.bbox[0])
                    top = max(img_meta["top"], pg.bbox[1])
                    x1 = min(img_meta["x1"], pg.bbox[2])
                    bottom = min(img_meta["bottom"], pg.bbox[3])
                    if x0 >= x1 or top >= bottom:
                        continue
                    cropped_page = pg.crop((x0, top, x1, bottom))
                    # Render the cropped view into a high-res PNG object
                    rendered_image = cropped_page.to_image(resolution=150)
                    page.images.append(rendered_image)
                pages.append(page)
        # open doc, compute content hash
        sha256 = hashlib.sha256()
        with open(file_path, "rb") as f:
            for block in iter(lambda: f.read(8192), b""):
                sha256.update(block)
        return (pages, sha256.hexdigest(), mdata)


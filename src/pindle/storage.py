"""Persistance for any pdf -> kindle projects.

A project on disk is a *folder*, not a single file:

    my_project/
    |-- manifest.json        <- a serialized Project (all boxes + metadata)
    `-- pages/               <- one rendered image per page
        |-- page_0000.png
        `-- page_0001.png


The manifest is the source of truth for structured data; the page images sit 
beside it as ordinary files. Crucially, ``Page.iamge_path`` stores a *relative*
path ("pages/page_0000.png"), never an absolute one, so the whole folder can be moved,
copied, or zipped an still open correctly on another machine. That is the 
filesystem analogue of storing box coordindates normalized rather than in pixels:
keep the stored data portable, and resolve to the concrete thing only on demand.

"""

from __future__ import annotations

import os
from pathlib import Path
from pydantic import ValidationError
from .model import Project


MANIFEST_NAME = "manifest.json"
PAGES_DIRNAME = "pages"
CROPS_DIRNAME = "crops"



class StorageError(Exception):
    """Raised when a project cannot be loaded or saved.

    A single project-specific exception type means callers can catch *our*
    failures (missing manifest, corrupt manifest) distinctly from unrelated
    ones, without reaching for pydantic's or the OS's error types directly.
    """

class ProjectStore:
    """Reads and writes a project folder, and knows where everything in it lives.
    """

    def __init__(self, root: str | Path) -> None:
        self.root = Path(root)


    # -- Layout: Where our paths for saving project items lives -------------------------- #

    @property
    def manifest_path(self) -> Path:
        return self.root / MANIFEST_NAME

    @property
    def pages_dir(self) -> Path:
        return self.root / PAGES_DIRNAME

    @property
    def crops_dir(self) -> Path:
        return self.root / CROPS_DIRNAME

    def page_image_relpath(self, index: int) -> str:
        """The *relative* path to store in ``Page.image_path`` (portable; lands
        in the manifest). Zero-padded so filenames sort in page order.
        """
        return f"{PAGES_DIRNAME}/page_{index:04d}.png"

    def crop_image_relpath(self, page_index: int, order: int) -> str:
        """Relative path for a cropped box region. Names encode page + reading
        order so crops sort naturally and never collide.
        """
        return f"{CROPS_DIRNAME}/page_{page_index:04d}_box_{order:03d}.png"

    def resolve(self, relpath: str) -> Path:
        """Turn a stored relative path into a concrete absolute path on disk."""
        return self.root / relpath

    # --- read / write ------------------------------------------------------------------- #
    def init_dirs(self) -> None:
        """
        Create the project folder and its pages/ subfolder if they're absent.

        ``parents=True`` makes any missing parent folders too; ``exist_ok=True``
        makes this a no-op when they already exist, so it's safe to call every
        time you save.
        """

        self.pages_dir.mkdir(parents=True, exist_ok=True)

    def save(self, project: Project) -> None:
        """Serialize the project to its manifest, atomically.
        
        The atomic part: we write to a temporary file first, then ``os.replace``
        it over the real manifest. ``os.replace`` is an atomic rename, so if the 
        process dies mid-write you are left with either the complete old file or 
        the complete new one, never a half written, corrupt manifest. The temp
        file lives in the same folder so the rename stays on one filesystem
        (a cross-filesystem rename is not atomic).
        """

        self.init_dirs()
        json_text = project.model_dump_json(indent=2)
        tmp_path = self.root / (MANIFEST_NAME + ".tmp")
        tmp_path.write_text(json_text, encoding="utf-8")
        os.replace(tmp_path, self.manifest_path)


    def load(self) -> Project:
        """Read the manifest back into a validated Project.
        
        Two failures modes are translated into StorageError with a useful
        message: the manifest is missing, or it exists but isn't a valid
        project (bad JSON, or JSON that violates the model's rules).
        """
        if not self.manifest_path.exists():
            raise StorageError(f"no manifest found at {self.manifest_path}")
        json_text = self.manifest_path.read_text(encoding="utf-8")
        try:
            return Project.model_validate_json(json_text)
        except ValidationError as exc:
            raise StorageError(
                f"manifest at {self.manifest_path} is invalid: {exc}"
                ) from exc




























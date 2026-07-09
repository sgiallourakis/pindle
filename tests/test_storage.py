
"""
test_storage.py
Tests for project persistence.
 
These use pytest's built-in ``tmp_path`` fixture -- a fresh, unique temporary
directory handed to each test and cleaned up afterwards. It lets us exercise
real file I/O without touching the developer's actual filesystem or leaving
mess behind, and without tests interfering with one another.
"""

from __future__ import annotations
from pathlib import Path
import pytest
from pindle.model import BookMetadata, BoundingBox, Box, BoxType, Page, Project
from pindle.storage import ProjectStore, StorageError

def _sample_project() -> Project:
    return Project(
        source_filename="calc.pdf",
        metadata=BookMetadata(title="Calculus", edition="8th", subject="math"),
        tool_version="0.1.0",
        pages=[
            Page(
                index=0, width_px=1700, height_px=2200, dpi=200,
                image_path="pages/page_0000.png",
                boxes=[
                    Box(bbox=BoundingBox(x0=0.1, y0=0.1, x1=0.9, y1=0.3),
                        type=BoxType.HEADING, order=1),
                    Box(bbox=BoundingBox(x0=0.1, y0=0.35, x1=0.9, y1=0.9),
                        type=BoxType.PROSE, order=2),
                ],
            ),
        ],
    )

def test_save_then_load_roundtrip(tmp_path: Path) -> None:
    """The whole point: a project written to disk and read back is unchanged."""
    store = ProjectStore(tmp_path)
    project = _sample_project()
    store.save(project)
    assert store.load() == project

def test_save_creates_expected_layout(tmp_path: Path) -> None:
    store = ProjectStore(tmp_path)
    store.save(_sample_project())
    assert store.manifest_path.name == "manifest.json"
    assert store.manifest_path.exists()
    assert store.pages_dir.is_dir()

def test_load_missing_manifest_raises(tmp_path: Path) -> None:
    store = ProjectStore(tmp_path / "nope")
    with pytest.raises(StorageError):
        store.load()

def test_load_corrupt_manifest_raises(tmp_path: Path) -> None:
    store = ProjectStore(tmp_path)
    store.init_dirs()
    store.manifest_path.write_text("{this is not valid json", encoding="utf-8")
    with pytest.raises(StorageError):
        store.load()


def test_page_image_relpath_is_relative_and_zero_padded(tmp_path: Path) -> None:
    store = ProjectStore(tmp_path)
    assert store.page_image_relpath(0) == "pages/page_0000.png"
    assert store.page_image_relpath(42) == "pages/page_0042.png"

def test_resolve_joins_relpath_to_root(tmp_path: Path) -> None:
    store = ProjectStore(tmp_path)
    relpath = store.page_image_relpath(7)
    assert store.resolve(relpath) == tmp_path / "pages" / "page_0007.png"

def test_relative_paths_survive_moving_the_folder(tmp_path: Path) -> None:
    """The portability payoff: save under one root, then point a new store at a
    different location and the stored relative image_path still resolves.
    """

    original = ProjectStore(tmp_path / "here")
    original.save(_sample_project())

    # Simulate the folder being moved/copied elsewhere by opening it as if it
    # now lives at a diferent absolute path.

    moved = ProjectStore(tmp_path / "there")
    stored_relpath = original.load().pages[0].image_path
    assert stored_relpath == "pages/page_0000.png"      #relative, not absolute
    assert moved.resolve(stored_relpath) == tmp_path / "there" / "pages" / "page_0000.png"


def test_save_leaves_no_tmp_file_behind(tmp_path: Path) -> None:
    """The atomic write cleans up after itself: no stray .tmp on success.
    """
    store = ProjectStore(tmp_path)
    store.save(_sample_project())
    assert list(tmp_path.glob("*.tmp")) == []


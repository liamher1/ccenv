import shutil
from unittest.mock import patch

import pytest

from ccenv.ops import _safe_delete


def test_symlink_to_dir_unlinks_not_rmtrees(tmp_path, require_symlinks):
    """A symlink pointing at a directory must be unlinked, never passed to shutil.rmtree."""
    target = tmp_path / "target_dir"
    target.mkdir()
    link = tmp_path / "link"
    link.symlink_to(target)

    # Confirm the ambiguous case: is_dir() is True on a symlink-to-dir
    assert link.is_symlink()
    assert link.is_dir()

    with patch.object(shutil, "rmtree") as mock_rmtree:
        _safe_delete(link)

    mock_rmtree.assert_not_called()
    assert not link.exists()
    assert target.exists()  # source directory untouched


def test_symlink_to_file_unlinks(tmp_path, require_symlinks):
    target = tmp_path / "target.txt"
    target.write_text("content")
    link = tmp_path / "link"
    link.symlink_to(target)

    _safe_delete(link)

    assert not link.exists()
    assert target.exists()


def test_real_dir_removed(tmp_path):
    d = tmp_path / "real_dir"
    d.mkdir()
    (d / "nested.txt").write_text("content")

    _safe_delete(d)

    assert not d.exists()


def test_regular_file_deleted(tmp_path):
    f = tmp_path / "file.txt"
    f.write_text("content")

    _safe_delete(f)

    assert not f.exists()


def test_nonexistent_path_is_noop(tmp_path):
    _safe_delete(tmp_path / "does_not_exist")  # must not raise

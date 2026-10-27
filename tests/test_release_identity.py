"""Archive identity never borrows an unrelated parent checkout."""
import json
import pytest

from scripts.release_identity import identity
from scripts.export_submission import bind_inventory, sha


def test_archive_identity_ignores_parent_git_and_reports_unversioned_honestly(tmp_path, monkeypatch):
    (tmp_path / ".git").mkdir()
    archive = tmp_path / "extracted"
    archive.mkdir()
    def forbidden(*args, **kwargs):
        pytest.fail("An extracted archive must not invoke Git in a parent checkout")
    monkeypatch.setattr("subprocess.check_output", forbidden)
    assert identity(archive) == {"git_revision": None, "revision_source": "unversioned source"}
    (archive / "SUBMISSION_REVISION.json").write_text(json.dumps({"git_revision": "a" * 40}))
    assert identity(archive) == {"git_revision": "a" * 40, "revision_source": "submission archive"}


def test_archive_inventory_binding_preserves_semantics_across_git_line_endings():
    committed = b'{\n "documents": []\n}\n'
    prepared = committed.replace(b'\n', b'\r\n')
    body = json.dumps({"inventory_sha256": sha(prepared), "documents": [{"document_id": "fixed"}]}).encode()
    bound = json.loads(bind_inventory(body, prepared, committed))
    assert bound["inventory_sha256"] == sha(committed) and bound["documents"] == [{"document_id": "fixed"}]
    with pytest.raises(ValueError, match="differs"):
        bind_inventory(body, prepared, b'{"documents": ["different"]}')


def test_export_rejects_an_archive_before_reading_unrelated_parent_git(tmp_path, monkeypatch):
    from scripts import export_submission
    archive = tmp_path / "extracted"
    archive.mkdir()
    (tmp_path / ".git").mkdir()
    monkeypatch.setattr(export_submission, "ROOT", archive)
    def forbidden(*args, **kwargs):
        pytest.fail("No Git subprocess may run for an extracted archive")
    monkeypatch.setattr("subprocess.check_output", forbidden)
    with pytest.raises(ValueError, match="Git checkout"):
        export_submission.build(tmp_path / "wrong-source.zip")

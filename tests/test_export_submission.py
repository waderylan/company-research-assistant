"""The submission archive never ships secrets, local state or generated data by default."""

import pytest

from scripts.export_submission import included


@pytest.mark.parametrize("path", [".env", ".env.local", ".env.production", ".codex-tmp/x.json", "artifacts/ragas/judge.json", "AI_TRANSCRIPT.md",
                                  "src/__pycache__/main.cpython-313.pyc", ".git/config", ".venv/lib/x.py", "chroma_index/chroma.sqlite3", "data/corpus/raw/a.html", "data/financials/manifest.json", ".codex/auth.json", ".config/gcloud/state.json", "credentials.json", ".cloud-run-url"])
def test_secrets_local_state_and_generated_data_are_excluded(path):
    assert not included(path)


@pytest.mark.parametrize("path", [".env.example", "README.md", "requirements.txt", "PROCESS_LOG.md", "docs/architecture.md", "docs/evaluation.md", "src/supervisor.py", "data/source_inventory.json"])
def test_documents_source_and_placeholders_are_included(path):
    assert included(path)


def test_runtime_data_is_added_only_on_request_and_secrets_stay_out():
    assert included("chroma_index/chroma.sqlite3", with_runtime_data=True) and included("data/corpus/manifest.json", with_runtime_data=True)
    assert not included(".env", with_runtime_data=True) and not included("artifacts/x.json", with_runtime_data=True)

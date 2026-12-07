"""Document ingestion and untrusted-rendering resilience tests."""
from __future__ import annotations

from unittest.mock import MagicMock, patch

from langchain_core.documents import Document

from ingestion.ingest import load_pdf_docs


def test_corrupt_pdf_is_reported_and_skipped(monkeypatch, tmp_path, capsys):
    import config

    monkeypatch.setattr(config, "SCHEME_DOCS_DIR", str(tmp_path))
    (tmp_path / "broken.pdf").write_bytes(b"%PDF-1.4 not really a pdf")

    fake_loader = MagicMock()
    fake_loader.return_value.load.side_effect = ValueError("cannot parse PDF")
    with patch("langchain_community.document_loaders.PyPDFLoader", fake_loader):
        docs = load_pdf_docs()

    assert docs == []
    assert "WARNING" in capsys.readouterr().out


def test_valid_pdf_metadata_source_is_set(monkeypatch, tmp_path):
    import config

    monkeypatch.setattr(config, "SCHEME_DOCS_DIR", str(tmp_path))
    (tmp_path / "scheme.pdf").write_bytes(b"%PDF-1.4 fake but loader is mocked")

    fake_loader = MagicMock()
    fake_loader.return_value.load.return_value = [
        Document(page_content="Eligibility Criteria: rural households", metadata={"page": 0})
    ]
    with patch("langchain_community.document_loaders.PyPDFLoader", fake_loader):
        docs = load_pdf_docs()

    assert len(docs) == 1
    assert docs[0].metadata["source"] == "scheme.pdf"


def test_docx_load_error_is_reported_and_skipped(monkeypatch, tmp_path, capsys):
    import config

    monkeypatch.setattr(config, "SCHEME_DOCS_DIR", str(tmp_path))
    (tmp_path / "scheme.docx").write_bytes(b"PK fake docx")

    fake_loader = MagicMock()
    fake_loader.return_value.load.side_effect = RuntimeError("bad archive")
    with patch("langchain_community.document_loaders.Docx2txtLoader", fake_loader):
        docs = load_pdf_docs()

    assert docs == []
    assert "WARNING" in capsys.readouterr().out


def test_unsupported_files_are_ignored(monkeypatch, tmp_path):
    import config

    monkeypatch.setattr(config, "SCHEME_DOCS_DIR", str(tmp_path))
    (tmp_path / "notes.exe").write_bytes(b"MZ")
    docs = load_pdf_docs()
    assert docs == []

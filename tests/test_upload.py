from collections.abc import Iterator
from io import BytesIO
from pathlib import Path
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from pypdf import PdfWriter

from rag_project.api.dependencies import get_session
from rag_project.main import app

client = TestClient(app)


class FakeSession:
    def __init__(self) -> None:
        self.committed = False

    def commit(self) -> None:
        self.committed = True


@pytest.fixture(autouse=True)
def fake_session() -> Iterator[FakeSession]:
    session = FakeSession()
    app.dependency_overrides[get_session] = lambda: session
    yield session
    app.dependency_overrides.clear()


def test_rejects_png() -> None:
    response = client.post(
        "/documents/upload",
        files={"file": ("bild.png", b"abcTEST", "image/png")},
    )
    assert response.status_code == 415


def test_rejects_empty() -> None:
    response = client.post(
        "/documents/upload",
        files={"file": ("file.txt", b"", "text/plain")},
    )
    assert response.status_code == 400


def test_upload_successful(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RAG_PROJECT_UPLOAD_DIR", str(tmp_path))
    content = b"test"
    response = client.post(
        "/documents/upload",
        files={"file": ("file.txt", content, "text/plain")},
    )
    assert response.status_code == 201
    body = response.json()
    assert "document_id" in body
    assert body["size_bytes"] == len(content)
    saved = list(tmp_path.iterdir())
    assert len(saved) == 1
    assert saved[0].read_bytes() == content


def test_pdf_upload_uses_filename_for_missing_title(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, fake_session: FakeSession
) -> None:
    monkeypatch.setenv("RAG_PROJECT_UPLOAD_DIR", str(tmp_path))
    insert = MagicMock()
    monkeypatch.setattr("rag_project.api.upload.insert_document", insert)
    writer = PdfWriter()
    writer.add_blank_page(width=200, height=200)
    buffer = BytesIO()
    writer.write(buffer)

    response = client.post(
        "/documents/upload",
        files={"file": ("annual_report.pdf", buffer.getvalue(), "application/pdf")},
    )

    assert response.status_code == 201
    assert fake_session.committed
    metadata = insert.call_args.kwargs["document"].metadata
    assert metadata.title == "annual report"
    assert metadata.sources["title"] == "filename"

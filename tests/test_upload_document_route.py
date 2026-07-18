"""Standalone tests for POST /documents/upload — does not modify app code."""

import io
import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Block heavy ML/Celery imports before the app loads.
_mock_index_task = MagicMock()
_mock_index_task.delay = MagicMock()
sys.modules.setdefault("app.services.document_service", MagicMock())
sys.modules.setdefault(
    "app.workers.indexing_worker",
    MagicMock(index_document_task=_mock_index_task),
)

from fastapi.testclient import TestClient

from app.main import app
from app.core.security import get_current_user
from app.db.database import get_db
from app.models.user import User


def _fake_user(user_id: int = 1) -> User:
    user = User()
    user.id = user_id
    user.email = "test@example.com"
    user.hashed_password = "hashed"
    return user


class UploadDocumentRouteTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.upload_dir = tempfile.mkdtemp()
        self.mock_db = MagicMock()
        self.mock_document = MagicMock()
        self.mock_document.id = 42
        self.mock_document.filename = "sample.pdf"
        self.mock_document.status = "processing"

        def override_get_db():
            yield self.mock_db

        app.dependency_overrides[get_current_user] = lambda: _fake_user()
        app.dependency_overrides[get_db] = override_get_db

        self.delay_patch = patch(
            "app.api.document_routes.index_document_task.delay",
            return_value=None,
        )
        self.patches = [
            patch("app.api.document_routes.UPLOAD_DIR", self.upload_dir),
            self.delay_patch,
            patch("app.api.document_routes.Document", return_value=self.mock_document),
        ]
        self.mock_delay = self.delay_patch.start()
        for p in self.patches:
            if p is not self.delay_patch:
                p.start()

    def tearDown(self):
        app.dependency_overrides.clear()
        for p in self.patches:
            p.stop()

    def test_upload_pdf_success(self):
        pdf_bytes = b"%PDF-1.4 minimal test content"
        response = self.client.post(
            "/documents/upload",
            files={"file": ("sample.pdf", io.BytesIO(pdf_bytes), "application/pdf")},
            headers={"Authorization": "Bearer fake-token"},
        )

        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["id"], 42)
        self.assertEqual(body["filename"], "sample.pdf")
        self.assertEqual(body["status"], "processing")

        saved_path = os.path.join(self.upload_dir, "1_sample.pdf")
        self.assertTrue(os.path.isfile(saved_path))
        with open(saved_path, "rb") as f:
            self.assertEqual(f.read(), pdf_bytes)

        self.mock_db.add.assert_called_once()
        self.mock_db.commit.assert_called_once()
        self.mock_db.refresh.assert_called_once_with(self.mock_document)
        self.mock_delay.assert_called_once_with(saved_path, 42, 1)

    def test_upload_rejects_non_pdf(self):
        response = self.client.post(
            "/documents/upload",
            files={"file": ("notes.txt", io.BytesIO(b"hello"), "text/plain")},
            headers={"Authorization": "Bearer fake-token"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["detail"], "Only PDF files are supported")
        self.mock_delay.assert_not_called()
        self.mock_db.add.assert_not_called()

    def test_upload_requires_auth(self):
        app.dependency_overrides.pop(get_current_user, None)

        response = self.client.post(
            "/documents/upload",
            files={"file": ("sample.pdf", io.BytesIO(b"%PDF"), "application/pdf")},
        )

        self.assertEqual(response.status_code, 401)


if __name__ == "__main__":
    unittest.main(verbosity=2)

from types import SimpleNamespace

from django.contrib.auth.models import AnonymousUser
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase
from rest_framework.exceptions import ValidationError

from .media_api import CanEditMedia, DocumentSerializer


class DocumentMediaSecurityTests(SimpleTestCase):
    def test_anonymous_cannot_edit_documents(self):
        request = SimpleNamespace(user=AnonymousUser())
        self.assertFalse(CanEditMedia().has_permission(request, None))

    def test_fake_pdf_is_rejected(self):
        upload = SimpleUploadedFile('fake.pdf', b'<script>invalid</script>')
        with self.assertRaises(ValidationError):
            DocumentSerializer().validate_file(upload)

    def test_pdf_without_end_marker_is_rejected(self):
        upload = SimpleUploadedFile('truncated.pdf', b'%PDF-1.7\ntruncated')
        with self.assertRaises(ValidationError):
            DocumentSerializer().validate_file(upload)

    def test_oversize_document_is_rejected(self):
        upload = SimpleUploadedFile('large.pdf', b'%PDF-1.7\n%%EOF')
        upload.size = 21 * 1024 * 1024
        with self.assertRaises(ValidationError):
            DocumentSerializer().validate_file(upload)

from io import BytesIO
from PIL import Image
from django.test import SimpleTestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.exceptions import ValidationError
from .media_api import inspect_image


class MediaValidationTests(SimpleTestCase):
    def test_valid_image(self):
        stream = BytesIO()
        Image.new('RGB', (12, 8)).save(stream, format='PNG')
        upload = SimpleUploadedFile('image.png', stream.getvalue())
        self.assertEqual(inspect_image(upload), ('PNG', 12, 8))
        self.assertEqual(upload.tell(), 0)

    def test_fake_image_and_oversize(self):
        with self.assertRaises(ValidationError):
            inspect_image(SimpleUploadedFile('fake.png', b'<script>bad</script>'))
        upload = SimpleUploadedFile('big.png', b'x')
        upload.size = 11 * 1024 * 1024
        with self.assertRaises(ValidationError):
            inspect_image(upload)

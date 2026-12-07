import uuid
from io import BytesIO
from PIL import Image, UnidentifiedImageError
from rest_framework import serializers, generics
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.pagination import LimitOffsetPagination
from .models import MediaAsset
from .builder_api import DemoOnly


def inspect_image(upload):
    if upload.size > 10 * 1024 * 1024:
        raise serializers.ValidationError('Максимальный размер изображения — 10 МБ.')
    try:
        raw = upload.read()
        with Image.open(BytesIO(raw)) as image:
            if image.format not in {'PNG', 'JPEG', 'WEBP'}:
                raise serializers.ValidationError('Разрешены PNG, JPEG и WebP.')
            if image.width * image.height > 25_000_000:
                raise serializers.ValidationError('Максимальное разрешение — 25 мегапикселей.')
            metadata = (image.format, image.width, image.height)
            image.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise serializers.ValidationError('Файл не является корректным изображением.') from error
    finally:
        upload.seek(0)
    return metadata


class MediaSerializer(serializers.ModelSerializer):
    url = serializers.SerializerMethodField()

    class Meta:
        model = MediaAsset
        fields = ['id', 'file', 'url', 'original_name', 'alt', 'caption', 'mime_type', 'size', 'width', 'height', 'created_at']
        read_only_fields = ['id', 'original_name', 'mime_type', 'size', 'width', 'height', 'created_at']
        extra_kwargs = {'file': {'write_only': True}}

    def get_url(self, obj):
        return obj.file.url

    def validate_file(self, upload):
        self.image_metadata = inspect_image(upload)
        return upload

    def create(self, validated_data):
        upload = validated_data['file']
        original_name = upload.name
        fmt, width, height = self.image_metadata
        extension = {'JPEG':'jpg', 'PNG':'png', 'WEBP':'webp'}[fmt]
        upload.name = f'{uuid.uuid4().hex}.{extension}'
        asset = MediaAsset(**validated_data, original_name=original_name[:255], size=upload.size,
                           width=width, height=height, mime_type=f'image/{"jpeg" if fmt == "JPEG" else fmt.lower()}')
        try:
            asset.save()
        except Exception:
            if asset.file and asset.file._committed:
                asset.file.delete(save=False)
            raise
        return asset


class MediaPagination(LimitOffsetPagination):
    default_limit = 24
    max_limit = 100


class MediaListCreate(generics.ListCreateAPIView):
    queryset = MediaAsset.objects.order_by('-created_at')
    serializer_class = MediaSerializer
    authentication_classes = []
    permission_classes = [DemoOnly]
    parser_classes = [MultiPartParser, FormParser]
    pagination_class = MediaPagination

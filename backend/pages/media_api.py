import uuid
from io import BytesIO
from PIL import Image, UnidentifiedImageError
from rest_framework import serializers, generics, permissions
from rest_framework.authentication import SessionAuthentication
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.pagination import LimitOffsetPagination
from .models import MediaAsset


class CanEditMedia(permissions.BasePermission):
    def has_permission(self, request, view):
        user = request.user
        return user.is_authenticated and user.is_active and user.groups.filter(name__in=['Editor', 'Administrator']).exists()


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
        mime_type = f'image/{"jpeg" if fmt == "JPEG" else fmt.lower()}'
        return self.store(validated_data, original_name, extension, mime_type, width, height)

    def store(self, validated_data, original_name, extension, mime_type, width, height):
        upload = validated_data['file']
        upload.name = f'{uuid.uuid4().hex}.{extension}'
        asset = MediaAsset(**validated_data, original_name=original_name[:255], size=upload.size,
                           width=width, height=height, mime_type=mime_type)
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
    queryset = MediaAsset.objects.filter(mime_type__startswith='image/').order_by('-created_at')
    serializer_class = MediaSerializer
    authentication_classes = [SessionAuthentication]
    permission_classes = [CanEditMedia]
    parser_classes = [MultiPartParser, FormParser]
    pagination_class = MediaPagination


class DocumentSerializer(MediaSerializer):
    def validate_file(self, upload):
        if upload.size > 20 * 1024 * 1024:
            raise serializers.ValidationError('Максимальный размер PDF — 20 МБ.')
        header = upload.read(8)
        upload.seek(max(0, upload.size - 1024))
        ending = upload.read().rstrip()
        upload.seek(0)
        if not header.startswith(b'%PDF-') or not ending.endswith(b'%%EOF'):
            raise serializers.ValidationError('Выберите корректный PDF-файл.')
        return upload

    def create(self, validated_data):
        return self.store(validated_data, validated_data['file'].name, 'pdf', 'application/pdf', 0, 0)


class DocumentListCreate(MediaListCreate):
    queryset = MediaAsset.objects.filter(mime_type='application/pdf').order_by('-created_at')
    serializer_class = DocumentSerializer
    permission_classes = [CanEditMedia]

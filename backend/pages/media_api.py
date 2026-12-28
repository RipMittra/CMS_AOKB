import uuid
from io import BytesIO
from PIL import Image, ImageOps, UnidentifiedImageError
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework import serializers, generics, permissions
from rest_framework.authentication import SessionAuthentication
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework.pagination import LimitOffsetPagination
from .models import MediaAsset


MAX_IMAGE_PIXELS = 25_000_000
MAX_WEBP_DIMENSION = 16_383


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
            if image.width * image.height > MAX_IMAGE_PIXELS:
                raise serializers.ValidationError('Максимальное разрешение — 25 мегапикселей.')
            metadata = (image.format, image.width, image.height)
            image.verify()
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError) as error:
        raise serializers.ValidationError('Файл не является корректным изображением.') from error
    finally:
        upload.seek(0)
    return metadata


def convert_to_webp(upload):
    try:
        with Image.open(upload) as source, BytesIO() as output:
            if max(source.size) > MAX_WEBP_DIMENSION:
                raise serializers.ValidationError('Ширина и высота изображения для WebP не могут превышать 16 383 пикселя.')

            options = {'lossless': source.format == 'PNG', 'quality': 85}
            if source.mode in {'RGB', 'RGBA', 'P'} and source.info.get('icc_profile'):
                options['icc_profile'] = source.info['icc_profile']

            if getattr(source, 'is_animated', False):
                first_frame = int(source.info.get('default_image', False))
                frame_count = source.n_frames - first_frame
                if source.width * source.height * frame_count > MAX_IMAGE_PIXELS:
                    raise serializers.ValidationError('Суммарное разрешение кадров PNG не должно превышать 25 мегапикселей.')

                frames = []
                durations = []
                for index in range(first_frame, source.n_frames):
                    source.seek(index)
                    frames.append(source.convert('RGBA'))
                    durations.append(round(source.info['duration']))
                image = frames[0]
                if frame_count > 1:
                    options.update(save_all=True, append_images=frames[1:], duration=durations,
                                   loop=source.info.get('loop', 0))
            else:
                image = ImageOps.exif_transpose(source)

            image.save(output, format='WEBP', **options)
            return SimpleUploadedFile(upload.name, output.getvalue(), content_type='image/webp'), image.size
    except (OSError, ValueError, Image.DecompressionBombError) as error:
        raise serializers.ValidationError('Не удалось преобразовать изображение в WebP.') from error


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
        fmt, width, height = inspect_image(upload)
        if fmt != 'WEBP':
            upload, (width, height) = convert_to_webp(upload)
        self.image_dimensions = width, height
        return upload

    def create(self, validated_data):
        original_name = validated_data['file'].name
        width, height = self.image_dimensions
        return self.store(validated_data, original_name, 'webp', 'image/webp', width, height)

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


class VideoSerializer(MediaSerializer):
    def validate_file(self, upload):
        if upload.size > 512 * 1024 * 1024:
            raise serializers.ValidationError('Максимальный размер видео — 512 МБ.')
        # Inspect MP4 box headers without loading the movie into memory.
        offset = 0
        boxes = set()
        try:
            for _ in range(10000):
                if offset == upload.size:
                    break
                upload.seek(offset)
                header = upload.read(16)
                if len(header) < 8:
                    break
                size = int.from_bytes(header[:4], 'big')
                kind = header[4:8]
                if not offset and (kind != b'ftyp' or size < 16 or header[8:12] not in
                                   (b'isom', b'iso2', b'iso5', b'iso6', b'mp41', b'mp42', b'avc1', b'M4V ')):
                    break
                if size == 1:
                    size = int.from_bytes(header[8:16], 'big')
                    if size < 16:
                        break
                elif size == 0:
                    size = upload.size - offset
                if size < 8 or offset + size > upload.size:
                    break
                boxes.add(kind)
                offset += size
        finally:
            upload.seek(0)
        if offset != upload.size or not {b'ftyp', b'moov', b'mdat'} <= boxes:
            raise serializers.ValidationError('Выберите целый файл MP4.')
        return upload

    def create(self, validated_data):
        return self.store(validated_data, validated_data['file'].name, 'mp4', 'video/mp4', 0, 0)


class VideoUpload(generics.CreateAPIView):
    serializer_class = VideoSerializer
    authentication_classes = [SessionAuthentication]
    permission_classes = [CanEditMedia]
    parser_classes = [MultiPartParser]

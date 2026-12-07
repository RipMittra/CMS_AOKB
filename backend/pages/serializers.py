from rest_framework import serializers
from .models import Page
from .block_validation import validate_content
from .page_document import normalize_document


class PageSerializer(serializers.ModelSerializer):
    def validate_content(self, value):
        try:
            return normalize_document(value)
        except ValueError as error:
            raise serializers.ValidationError(str(error)) from error

    content = serializers.JSONField(
        required=False,
        default=lambda: {'schemaVersion': 2, 'blocks': []},
        allow_null=False
    )

    published_content = serializers.JSONField(
        required=False,
        default=dict,
        allow_null=False
    )

    class Meta:
        model = Page
        fields = [
            'id',
            'title',
            'slug',
            'created_by',
            'content',
            'published_content',
            'is_published',
            'created_at',
            'updated_at',
        ]

        read_only_fields = [
            'id',
            'created_by',
            'published_content',
            'is_published',
            'created_at',
            'updated_at',
        ]

    def create(self, validated_data):
        if validated_data.get('content') is None:
            validated_data['content'] = {}

        if validated_data.get('published_content') is None:
            validated_data['published_content'] = {}

        return Page.objects.create(**validated_data)


class PublicPageSerializer(serializers.ModelSerializer):
    content = serializers.JSONField(
        source='published_content',
        read_only=True
    )

    class Meta:
        model = Page
        fields = [
            'id',
            'title',
            'slug',
            'content',
            'is_published',
            'created_at',
            'updated_at',
        ]

        read_only_fields = fields

from django.db.models.signals import post_migrate
from django.dispatch import receiver
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType

from .models import Page


@receiver(post_migrate)
def create_user_groups(sender, **kwargs):
    if sender.name != 'pages':
        return

    # Создаём группы
    administrator, administrator_created = Group.objects.get_or_create(
        name='Administrator'
    )

    editor, editor_created = Group.objects.get_or_create(
        name='Editor'
    )

    author, author_created = Group.objects.get_or_create(
        name='Author'
    )

    # Получаем разрешения модели Page
    content_type = ContentType.objects.get_for_model(Page)

    permissions = Permission.objects.filter(
        content_type=content_type
    )

    permission_map = {
        permission.codename: permission
        for permission in permissions
    }

    # Администратор получает все стандартные права Page
    # Existing role assignments must survive schema migrations.
    if administrator_created:
        administrator.permissions.set(permissions)

    # Редактор может просматривать, создавать и изменять страницы
    editor_permissions = [
        'view_page',
        'add_page',
        'change_page',
    ]

    editor.permissions.set([
        permission_map[codename]
        for codename in editor_permissions
        if codename in permission_map
    ])

    # Автор может просматривать и создавать страницы
    # Редактирование будет дополнительно ограничено в API
    author_permissions = [
        'view_page',
        'add_page',
    ]

    author.permissions.set([
        permission_map[codename]
        for codename in author_permissions
        if codename in permission_map
    ])
import uuid
from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import nsi.storage


class Migration(migrations.Migration):
    dependencies = [('pages', '0022_service_manual_price'), migrations.swappable_dependency(settings.AUTH_USER_MODEL)]

    operations = [
        migrations.CreateModel(
            name='ServiceExcelSource',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('original_name', models.CharField(max_length=255)),
                ('source_file', models.FileField(storage=nsi.storage.private_source_storage, upload_to='service-excel/')),
                ('rows', models.JSONField(default=list)),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
                ('uploaded_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
        ),
    ]

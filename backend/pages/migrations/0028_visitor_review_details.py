from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [('pages', '0027_visitor_review')]

    operations = [
        migrations.AddField(
            model_name='visitorreview', name='rating',
            field=models.PositiveSmallIntegerField(null=True, blank=True),
        ),
        migrations.AddField(
            model_name='visitorreview', name='contact',
            field=models.CharField(max_length=160, blank=True, default=''),
        ),
        migrations.AddConstraint(
            model_name='visitorreview',
            constraint=models.CheckConstraint(
                condition=models.Q(rating__isnull=True) | models.Q(rating__range=(1, 5)),
                name='visitor_review_rating_range',
            ),
        ),
    ]


from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('workspaces', '0001_initial'),
    ]

    operations = [
        migrations.AlterField(
            model_name='room',
            name='owner',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.SET_NULL,
                related_name='owned_rooms',
                to='auth.user',
            ),
        ),
        migrations.AddField(
            model_name='room',
            name='slug',
            field=models.SlugField(
                blank=True,
                max_length=100,
                null=True,
                unique=True,
            ),
        ),
        migrations.AddField(
            model_name='room',
            name='legacy_name',
            field=models.CharField(
                blank=True,
                max_length=100,
                null=True,
                unique=True,
            ),
        ),
        migrations.CreateModel(
            name='YUpdate',
            fields=[
                ('id', models.BigAutoField(
                    auto_created=True,
                    primary_key=True,
                    serialize=False,
                    verbose_name='ID',
                )),
                ('update', models.BinaryField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('room', models.ForeignKey(
                    on_delete=django.db.models.deletion.CASCADE,
                    related_name='y_updates',
                    to='workspaces.room',
                )),
            ],
            options={'ordering': ['id']},
        ),
        migrations.AddIndex(
            model_name='yupdate',
            index=models.Index(
                fields=['room', 'id'],
                name='workspace_y_room_id_idx',
            ),
        ),
        migrations.AlterUniqueTogether(
            name='roommember',
            unique_together=set(),
        ),
        migrations.AddConstraint(
            model_name='roommember',
            constraint=models.UniqueConstraint(
                fields=('room', 'user'),
                name='unique_room_member',
            ),
        ),
        migrations.AlterUniqueTogether(
            name='projectfile',
            unique_together=set(),
        ),
        migrations.AddConstraint(
            model_name='projectfile',
            constraint=models.UniqueConstraint(
                fields=('room', 'path'),
                name='unique_project_file_path',
            ),
        ),
    ]

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('backend', '0011_paredes_iniciales'),
    ]

    operations = [
        migrations.AlterField(
            model_name='inventario',
            name='fichas',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='inventario',
            name='aposto_en_visita',
            field=models.BooleanField(default=False),
        ),
        migrations.CreateModel(
            name='Punto',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('x', models.IntegerField(default=50)),
                ('y', models.IntegerField(default=50)),
                ('valor', models.IntegerField(default=5)),
            ],
        ),
    ]

from django.db import migrations

# Los tres rectangulos que antes estaban escritos a mano en views.py, ahora como filas
# de la tabla Pared (x, y, ancho, alto) para que se puedan romper.
PAREDES = [(550, 150, 101, 50), (550, 201, 101, 49), (550, 251, 101, 50)]


def crear_paredes(apps, schema_editor):
    Pared = apps.get_model('backend', 'Pared')
    if not Pared.objects.exists():
        for x, y, ancho, alto in PAREDES:
            Pared.objects.create(x=x, y=y, ancho=ancho, alto=alto)


class Migration(migrations.Migration):

    dependencies = [
        ('backend', '0010_inventario_puerta'),
    ]

    operations = [
        migrations.RunPython(crear_paredes, migrations.RunPython.noop),
    ]

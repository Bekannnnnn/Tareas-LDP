from django.db import models


class Personaje(models.Model):
    nombre = models.CharField(max_length=50)
    x = models.IntegerField(default=50)
    y = models.IntegerField(default=50)
    velocidad = models.IntegerField(default=25)
    direccion = models.CharField(max_length=1)
    imagen = models.ImageField(upload_to='static')

    def __str__(self):
        return f"{self.nombre} {self.id}"

class PersonajeSeleccionado(models.Model):
    seleccionado = models.ForeignKey('Personaje', on_delete=models.CASCADE)

class Pared(models.Model):
    x = models.IntegerField(default=50)
    y = models.IntegerField(default=50)
    ancho = models.IntegerField(default=50)
    alto = models.IntegerField(default=50)

class Bala(models.Model):
    personaje = models.ForeignKey('Personaje', on_delete=models.CASCADE)
    x = models.IntegerField(default=50)
    y = models.IntegerField(default=50)
    velocidad = models.IntegerField(default=50)
    talla = models.IntegerField(default=5)
    direccion = models.CharField(max_length=1)


class Inventario(models.Model):

    personaje = models.OneToOneField('Personaje', on_delete=models.CASCADE)
    fichas = models.IntegerField(default=0)
    paredes_rompibles = models.IntegerField(default=0)
    puerta_magica = models.IntegerField(default=0)
    pasos_veloces = models.IntegerField(default=0)
    aposto_en_visita = models.BooleanField(default=False)

    lab_x = models.IntegerField(default=50)
    lab_y = models.IntegerField(default=50)

    def __str__(self):
        return f"Inventario de {self.personaje}"


class Puerta(models.Model):

    x = models.IntegerField(default=0)
    y = models.IntegerField(default=0)
    ancho = models.IntegerField(default=33)
    alto = models.IntegerField(default=66)
    destino = models.CharField(max_length=30, default='apuesta')
    expira = models.DateTimeField()


class Punto(models.Model):

    x = models.IntegerField(default=50)
    y = models.IntegerField(default=50)
    valor = models.IntegerField(default=5)

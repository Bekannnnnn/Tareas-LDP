from django.contrib import admin
from backend.models import Personaje, PersonajeSeleccionado, Bala, Pared, Puerta, Inventario
# Register your models here.

admin.site.register(Personaje)
admin.site.register(PersonajeSeleccionado)
admin.site.register(Bala)
admin.site.register(Pared)
admin.site.register(Puerta)
admin.site.register(Inventario)
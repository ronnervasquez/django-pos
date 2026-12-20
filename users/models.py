from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    comercio = models.ForeignKey(
        'comercios.Comercio', on_delete=models.PROTECT, null=True, blank=True,
        related_name='usuarios',
        help_text='Comercio cuyos pedidos gestiona. Vacío para administradores del sistema.',
    )

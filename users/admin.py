from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as DjangoUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(DjangoUserAdmin):
    list_display = ['username', 'comercio', 'is_staff', 'is_active']
    fieldsets = [*DjangoUserAdmin.fieldsets, ('Comercio', {'fields': ['comercio']})]
    add_fieldsets = [*DjangoUserAdmin.add_fieldsets, ('Comercio', {'fields': ['comercio']})]

# Configura come utenti e account si gestiscono nell’amministrazione Django.
from django import forms
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm

from .models import User


class UtenteCreationForm(UserCreationForm):
    class Meta:
        model = User
        fields = ("email", "first_name")


class UtenteChangeForm(UserChangeForm):
    class Meta:
        model = User
        fields = "__all__"


# Configura la schermata Django Admin per gli account.
@admin.register(User)
class UserAdmin(BaseUserAdmin):
    form = UtenteChangeForm
    add_form = UtenteCreationForm
    ordering = ("email",)
    list_display = ("email", "first_name", "last_name", "is_staff", "is_active", "date_joined")
    list_filter = ("is_staff", "is_active")
    search_fields = ("email", "first_name", "last_name")
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Dati", {"fields": ("first_name", "last_name", "telefono")}),
        ("Permessi", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Date", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("email", "first_name", "password1", "password2", "is_staff")}),
    )

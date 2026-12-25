from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'elo_rating', 'current_streak', 'is_staff')
    fieldsets = BaseUserAdmin.fieldsets + (
        ('DSA Arena Stats', {'fields': ('elo_rating', 'current_streak')}),
    )
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ('DSA Arena Stats', {'fields': ('elo_rating', 'current_streak')}),
    )

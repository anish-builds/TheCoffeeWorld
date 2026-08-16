from django.contrib import admin

from tables.models import CafeTable


@admin.register(CafeTable)
class CafeTableAdmin(admin.ModelAdmin):
    list_display = ('table_number', 'capacity', 'status', 'location', 'is_active')
    list_filter = ('status', 'is_active')
    list_editable = ('status', 'is_active')
    search_fields = ('table_number', 'location')
    ordering = ('table_number',)

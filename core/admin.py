from django.contrib import admin

from core.models import NewsletterSubscriber


@admin.register(NewsletterSubscriber)
class NewsletterSubscriberAdmin(admin.ModelAdmin):
    list_display = ('email', 'is_active', 'created_at')
    list_filter = ('is_active',)
    search_fields = ('email',)
    ordering = ('-created_at',)
    list_editable = ('is_active',)
    readonly_fields = ('created_at',)

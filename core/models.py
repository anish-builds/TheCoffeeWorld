"""Core models — newsletter subscriber."""

from django.db import models
from django.core.validators import EmailValidator


class NewsletterSubscriber(models.Model):
    email = models.EmailField(
        unique=True,
        validators=[EmailValidator()],
        db_index=True,
    )
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Newsletter Subscriber'
        verbose_name_plural = 'Newsletter Subscribers'

    def __str__(self):
        return self.email

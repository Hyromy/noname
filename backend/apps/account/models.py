from django.conf import settings
from django.db import models


class ContactType(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class UserContact(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="contacts",
    )
    contact_type = models.ForeignKey(
        ContactType,
        on_delete=models.PROTECT,
        related_name="user_contacts",
    )

    value = models.CharField(max_length=255)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["user", "contact_type", "value"],
                name="unique_user_contact",
            )
        ]

    def __str__(self):
        return f"{self.contact_type}: {self.value}"

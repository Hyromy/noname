from django.db import models


def money(
    int_places: int = 8,
    decimal_places: int = 2,
    /,
    *,
    null: bool = False,
) -> models.DecimalField:
    return models.DecimalField(
        max_digits=int_places + decimal_places,
        decimal_places=decimal_places,
        blank=null,
        null=null,
    )


class Currency(models.Model):
    keycode = models.CharField(max_length=3, unique=True)
    symbol = models.CharField(max_length=1)

    def __str__(self):
        return self.keycode

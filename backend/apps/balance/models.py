from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.db import models
from django.utils import timezone


def _money(int_places: int = 8, decimal_places: int = 2, /) -> models.DecimalField:
    return models.DecimalField(
        max_digits=int_places + decimal_places,
        decimal_places=decimal_places,
    )


class Currency(models.Model):
    keycode = models.CharField(max_length=3, unique=True)
    symbol = models.CharField(max_length=1)

    def __str__(self):
        return self.keycode


class PaymentMethod(models.Model):
    name = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.name


class _Payment(models.Model):
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.PROTECT)

    paid_at = models.DateTimeField(default=timezone.now)
    reference = models.CharField(max_length=20, blank=True, default="")
    amount = _money()
    concept = models.CharField(max_length=40)

    class Meta:
        abstract = True
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="%(app_label)s_%(class)s_amount_positive",
            )
        ]


class CollaboratorPayment(_Payment):
    collaborator_work = models.ForeignKey(
        "core.CollaboratorWork",
        on_delete=models.PROTECT,
        related_name="payments",
    )

    def __str__(self):
        return f"{self.collaborator_work_id} - {self.amount}"


class Ticket(models.Model):
    project = models.ForeignKey(
        "core.Project",
        null=True,
        blank=True,
        on_delete=models.PROTECT,
        related_name="tickets",
    )
    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="tickets",
    )
    currency = models.ForeignKey(Currency, on_delete=models.PROTECT)

    created_at = models.DateTimeField(auto_now_add=True)
    due_at = models.DateField(null=True, blank=True)

    def __str__(self):
        return str(self.id)


class TicketPayment(_Payment):
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.PROTECT,
        related_name="payments",
    )

    def __str__(self):
        return f"Ticket<{self.ticket_id}> - {self.amount}"


class ConceptType(models.Model):
    name = models.CharField(max_length=50, unique=True)

    def __str__(self):
        return self.name


class RecurringCharge(models.Model):
    class Interval(models.IntegerChoices):
        MONTHLY = 1, "Monthly"
        SEMIANNUAL = 6, "Semiannual"
        YEARLY = 12, "Yearly"

    client = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="recurring_charges",
    )
    project = models.ForeignKey(
        "core.Project",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="recurring_charges",
    )
    concept_type = models.ForeignKey(ConceptType, on_delete=models.PROTECT)
    currency = models.ForeignKey(Currency, on_delete=models.PROTECT)

    concept = models.CharField(max_length=50)
    amount = _money()
    interval = models.PositiveSmallIntegerField(choices=Interval)
    next_due_at = models.DateField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(amount__gt=0),
                name="%(app_label)s_%(class)s_amount_positive",
            )
        ]

    def __str__(self):
        return f"{self.concept} ({self.get_interval_display()})"

    def save(self, *args, **kwargs):
        if self._state.adding and self.next_due_at is None:
            self.next_due_at = timezone.localdate() + relativedelta(
                months=self.interval
            )

        super().save(*args, **kwargs)


class TicketConcept(models.Model):
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.PROTECT,
        related_name="concepts",
    )
    concept_type = models.ForeignKey(ConceptType, on_delete=models.PROTECT)
    recurring_charge = models.ForeignKey(
        RecurringCharge,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="concepts",
    )

    subtotal = _money()
    concept = models.CharField(max_length=50)
    period_start = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["recurring_charge", "period_start"],
                name="unique_charge_period",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(
                        recurring_charge__isnull=True,
                        period_start__isnull=True,
                    )
                    | models.Q(
                        recurring_charge__isnull=False,
                        period_start__isnull=False,
                    )
                ),
                name="charge_and_period_together",
            ),
        ]

    def __str__(self):
        return f"{self.concept} - {self.subtotal}"

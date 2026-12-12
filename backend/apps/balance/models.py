from decimal import Decimal

from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Sum
from django.utils import timezone

from apps.currency.models import money


class PaymentMethod(models.Model):
    name = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.name


class _Payment(models.Model):
    payment_method = models.ForeignKey(PaymentMethod, on_delete=models.PROTECT)

    paid_at = models.DateTimeField(default=timezone.now)
    reference = models.CharField(max_length=20, blank=True, default="")
    amount = money()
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
    currency = models.ForeignKey("currency.Currency", on_delete=models.PROTECT)

    created_at = models.DateTimeField(auto_now_add=True)
    due_at = models.DateField(null=True, blank=True)

    @property
    def total(self) -> Decimal:
        return self.concepts.aggregate(total=Sum("subtotal"))["total"] or Decimal(
            "0.00"
        )

    @property
    def paid_amount(self) -> Decimal:
        return self.payments.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    @property
    def pending_balance(self) -> Decimal:
        return self.total - self.paid_amount

    def clean(self):
        super().clean()

        if (
            self.project_id
            and (client_id := self.client_id)
            and not self.project.clients.filter(pk=client_id).exists()
        ):
            raise ValidationError(
                {"client": "The selected client is not assigned to the selected project."}
            )

        if (pk := self.pk) and (self.concepts.exists() or self.payments.exists()):
            original_currency_id = (
                Ticket.objects.filter(pk=pk)
                .values_list("currency_id", flat=True)
                .first()
            )
            if original_currency_id != self.currency_id:
                raise ValidationError(
                    {"currency": "Cannot change the currency of a ticket that already has concepts or payments."}
                )

    def __str__(self):
        return str(self.id)


class TicketPayment(_Payment):
    ticket = models.ForeignKey(
        Ticket,
        on_delete=models.PROTECT,
        related_name="payments",
    )

    def clean(self):
        super().clean()

        if not self.ticket_id or (amount := self.amount) is None:
            return

        if not self.ticket.concepts.exists():
            return

        total = self.ticket.total
        already_paid = self.ticket.payments.exclude(pk=self.pk).aggregate(
            total=Sum("amount")
        )["total"] or Decimal("0.00")
        pending = total - already_paid

        if amount > pending:
            raise ValidationError(
                {"amount": f"Payment amount exceeds the pending balance ({pending})."}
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
    currency = models.ForeignKey("currency.Currency", on_delete=models.PROTECT)

    concept = models.CharField(max_length=50)
    amount = money()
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

    def clean(self):
        super().clean()

        if (
            self.project_id
            and (client_id := self.client_id)
            and not self.project.clients.filter(pk=client_id).exists()
        ):
            raise ValidationError(
                {"client": "The selected client is not assigned to the selected project."}
            )

        if (pk := self.pk) and self.concepts.exists():
            original_currency_id = (
                RecurringCharge.objects.filter(pk=pk)
                .values_list("currency_id", flat=True)
                .first()
            )
            if original_currency_id != self.currency_id:
                raise ValidationError(
                    {"currency": "Cannot change the currency of a recurring charge that has already generated tickets."}
                )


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

    subtotal = money()
    concept = models.CharField(max_length=50)
    period_start = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(subtotal__gte=0),
                name="balance_ticketconcept_subtotal_non_negative",
            ),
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

    def clean(self):
        super().clean()

        if not self.recurring_charge_id or not self.ticket_id:
            return

        errs: list[str] = []
        if self.recurring_charge.client_id != self.ticket.client_id:
            errs.append("The recurring charge belongs to a different client.")
        if self.recurring_charge.currency_id != self.ticket.currency_id:
            errs.append("The recurring charge currency does not match the ticket currency.")
        if self.recurring_charge.project_id != self.ticket.project_id:
            errs.append("The recurring charge project does not match the ticket project.")

        if errs:
            raise ValidationError({"recurring_charge": errs})

    def __str__(self):
        return f"{self.concept} - {self.subtotal}"

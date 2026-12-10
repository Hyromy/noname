from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

from apps.currency.models import money


class ProjectStatus(models.Model):
    name = models.CharField(max_length=20, unique=True)
    description = models.CharField(max_length=255)

    def __str__(self):
        return self.name


class ProjectCategory(models.Model):
    name = models.CharField(max_length=20, unique=True)
    description = models.CharField(max_length=255)

    def __str__(self):
        return self.name


class Project(models.Model):
    status = models.ForeignKey(ProjectStatus, on_delete=models.PROTECT)
    currency = models.ForeignKey(
        "currency.Currency",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    clients = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="client_projects",
        blank=True,
    )
    categories = models.ManyToManyField(
        ProjectCategory,
        related_name="projects",
        blank=True,
    )

    name = models.CharField(max_length=50)
    description = models.CharField(max_length=255)
    budget = money(null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(currency__isnull=True, budget__isnull=True)
                    | models.Q(currency__isnull=False, budget__gte=0)
                ),
                name="project_currency_and_budget_together",
            )
        ]

    def __str__(self):
        return self.name


class ProjectResource(models.Model):
    class Type(models.TextChoices):
        IMG = "img", "Image"
        DOC = "doc", "Document"
        LNK = "lnk", "Link"

    project = models.ForeignKey(
        Project,
        on_delete=models.PROTECT,
        related_name="resources",
    )

    type = models.CharField(max_length=3, choices=Type)
    name = models.CharField(max_length=50)
    url = models.URLField(max_length=255, blank=True, default="")
    provider = models.CharField(max_length=50, blank=True, default="")
    expires_at = models.DateField(null=True, blank=True)
    notes = models.CharField(max_length=255, blank=True, default="")

    def __str__(self):
        return f"{self.type} - {self.name}"


class WorkRoleType(models.Model):
    name = models.CharField(max_length=20, unique=True)
    description = models.CharField(max_length=255)

    def __str__(self):
        return self.name


class CollaboratorWork(models.Model):
    project = models.ForeignKey(
        Project,
        on_delete=models.PROTECT,
        related_name="collaborators",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="collaborations",
    )
    currency = models.ForeignKey(
        "currency.Currency",
        on_delete=models.PROTECT,
        blank=True,
        null=True,
    )
    work_role_type = models.ForeignKey(WorkRoleType, on_delete=models.PROTECT)

    agreed_payment = money(null=True)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    models.Q(currency__isnull=True, agreed_payment__isnull=True)
                    | models.Q(currency__isnull=False, agreed_payment__gte=0)
                ),
                name="collaborator_currency_and_payment_together",
            ),
            models.UniqueConstraint(
                fields=["project", "user", "work_role_type"],
                name="unique_project_collaborator_role",
            ),
        ]

    def clean(self):
        super().clean()

        if (pk := self.pk) and self.payments.exists():
            original_currency_id = (
                CollaboratorWork.objects.filter(pk=pk)
                .values_list("currency_id", flat=True)
                .first()
            )
            if original_currency_id != self.currency_id:
                raise ValidationError(
                    {"currency": "Cannot change the currency of a work agreement that already has payments."}
                )

    def __str__(self):
        return (
            f"{self.project.name} -> {self.user.username} ({self.work_role_type.name})"
        )

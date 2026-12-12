from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models, transaction
from django.db.models import F
from django.db.models.signals import m2m_changed
from django.dispatch import receiver

from apps.core.models import CollaboratorWork


def hex_color(default: str = "808080") -> models.CharField:
    return models.CharField(
        max_length=6,
        default=default,
        validators=[
            RegexValidator(
                regex=r"^[0-9A-F]{6}$",
                message="Use 6 uppercase hex characters",
            )
        ],
    )


class Board(models.Model):
    project = models.ForeignKey(
        "core.Project",
        on_delete=models.PROTECT,
        related_name="boards",
    )

    title = models.CharField(max_length=50)
    description = models.CharField(max_length=255)
    keycode = models.CharField(
        max_length=5,
        unique=True,
        validators=[
            RegexValidator(
                regex=r"^[A-Z]{2,5}$",
                message="Use from 2 to 5 uppercase characters",
            )
        ],
    )
    last_number = models.PositiveIntegerField(default=0, editable=False)

    def __str__(self):
        return self.title


class Sprint(models.Model):
    board = models.ForeignKey(
        Board,
        on_delete=models.PROTECT,
        related_name="sprints",
    )
    collaborators = models.ManyToManyField(
        "core.CollaboratorWork",
        related_name="sprints",
        blank=True,
    )

    title = models.CharField(max_length=50)
    description = models.CharField(max_length=500, blank=True, default="")
    open_at = models.DateTimeField(null=True, blank=True)
    close_at = models.DateTimeField(null=True, blank=True)
    estimated_start_at = models.DateField()
    estimated_finish_at = models.DateField()

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(estimated_finish_at__gte=F("estimated_start_at")),
                name="kanban_sprint_estimated_dates_order",
            ),
            models.CheckConstraint(
                condition=(
                    models.Q(open_at__isnull=True)
                    | models.Q(close_at__isnull=True)
                    | models.Q(close_at__gte=F("open_at"))
                ),
                name="kanban_sprint_actual_dates_order",
            ),
        ]

    def __str__(self):
        return f"{self.title}: {self.board.title}"


class Col(models.Model):
    class Type(models.TextChoices):
        TODO = "todo", "To do"
        PROG = "prog", "In progress"
        REVI = "revi", "Review"
        DONE = "done", "Done"
        CUST = "cust", "Custom"

    sprint = models.ForeignKey(
        Sprint,
        on_delete=models.PROTECT,
        related_name="cols",
    )

    name = models.CharField(max_length=20)
    activity_limit = models.PositiveSmallIntegerField(blank=True, null=True)
    color = hex_color()
    position = models.PositiveSmallIntegerField()
    type = models.CharField(max_length=4, choices=Type, default=Type.CUST)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["sprint", "position"],
                name="unique_col_position_per_sprint",
            ),
            models.UniqueConstraint(
                fields=["sprint", "name"],
                name="unique_col_name_per_sprint",
            ),
            models.CheckConstraint(
                condition=models.Q(activity_limit__isnull=True)
                | models.Q(activity_limit__gte=1),
                name="kanban_col_activity_limit_positive",
            ),
        ]

    def __str__(self):
        return f"{self.sprint.title} -> {self.name}"


class ActivityType(models.Model):
    name = models.CharField(max_length=20, unique=True)
    color = hex_color()
    icon = models.CharField(max_length=32)

    def __str__(self):
        return f"{self.name}"


class Activity(models.Model):
    col = models.ForeignKey(
        Col,
        on_delete=models.PROTECT,
        related_name="activities",
        blank=True,
        null=True,
    )
    sprint = models.ForeignKey(
        Sprint,
        on_delete=models.PROTECT,
        related_name="activities",
    )
    activity_type = models.ForeignKey(
        ActivityType,
        on_delete=models.PROTECT,
        related_name="activities",
    )
    user_assignee = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="activities_assignee",
        blank=True,
        null=True,
    )
    user_creator = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="activities_creator",
    )
    user_reviewer = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="activities_review",
        blank=True,
        null=True,
    )

    title = models.CharField(max_length=50)
    description = models.TextField()
    position = models.PositiveSmallIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    estimated_hours = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    real_hours = models.DecimalField(
        max_digits=5, decimal_places=2, null=True, blank=True
    )
    is_internal = models.BooleanField(default=False)
    number = models.PositiveIntegerField(editable=False)

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=models.Q(estimated_hours__isnull=True)
                | models.Q(estimated_hours__gte=0),
                name="kanban_activity_estimated_hours_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(real_hours__isnull=True)
                | models.Q(real_hours__gte=0),
                name="kanban_activity_real_hours_non_negative",
            ),
        ]

    def clean(self):
        super().clean()

        if self.col_id and self.sprint_id and self.col.sprint_id != self.sprint_id:
            raise ValidationError(
                {"col": "The selected column belongs to a different sprint."}
            )

    def save(self, *args, **kwargs):
        if not self._state.adding or self.number is not None:
            super().save(*args, **kwargs)
            return

        with transaction.atomic():
            board_id = self.sprint.board_id
            Board.objects.filter(pk=board_id).update(last_number=F("last_number") + 1)
            self.number = Board.objects.values_list("last_number", flat=True).get(
                pk=board_id
            )

            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.sprint.board.keycode}-{self.number}"


class ActivityHistory(models.Model):
    activity = models.ForeignKey(
        Activity,
        on_delete=models.PROTECT,
        related_name="history",
    )
    col = models.ForeignKey(Col, on_delete=models.PROTECT, blank=True, null=True)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    moved_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        col_name = self.col.name if self.col else "Backlog"
        return f"{self.activity} -> {col_name}"


class ActivityResponse(models.Model):
    activity = models.ForeignKey(
        Activity,
        on_delete=models.PROTECT,
        related_name="responses",
    )
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)

    content = models.CharField(max_length=500)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username}: {self.activity}"


@receiver(m2m_changed, sender=Sprint.collaborators.through)
def validate_sprint_collaborators(sender, instance, action, pk_set, **kwargs):
    if action == "pre_add" and pk_set:
        board_project_id = instance.board.project_id
        invalid_pks = (
            CollaboratorWork.objects.filter(pk__in=pk_set)
            .exclude(project_id=board_project_id)
            .values_list("pk", flat=True)
        )

        if invalid_pks:
            raise ValidationError(
                "Only collaborators assigned to the board's project can be added to the sprint."
            )

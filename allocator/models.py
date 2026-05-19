from django.db import models


class ScenarioRun(models.Model):
    """Optional persisted run metadata to keep the Django model layer present."""

    created_at = models.DateTimeField(auto_now_add=True)
    scenario_name = models.CharField(max_length=120)
    algorithm = models.CharField(max_length=40)
    assigned_count = models.PositiveIntegerField(default=0)
    unassigned_count = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["-created_at"]


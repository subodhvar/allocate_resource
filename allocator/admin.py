from django.contrib import admin

from allocator.models import ScenarioRun


@admin.register(ScenarioRun)
class ScenarioRunAdmin(admin.ModelAdmin):
    list_display = ("created_at", "scenario_name", "algorithm", "assigned_count", "unassigned_count")
    search_fields = ("scenario_name", "algorithm")


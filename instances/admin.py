from django.contrib import admin

from .models import Department, Cluster, DBInstance, InstanceStatistics


@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "code", "owner", "created_at")


@admin.register(Cluster)
class ClusterAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "department", "db_type", "vip")
    list_filter = ("department", "db_type")


@admin.register(DBInstance)
class DBInstanceAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "cluster", "host", "port", "username",
                    "status", "last_rotated_at")
    list_filter = ("cluster", "status")
    search_fields = ("name", "host")


@admin.register(InstanceStatistics)
class InstanceStatisticsAdmin(admin.ModelAdmin):
    list_display = ("stat_date", "department", "cluster", "instance_count")
    list_filter = ("stat_date", "department")

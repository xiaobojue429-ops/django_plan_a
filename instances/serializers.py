"""序列化器：部门 / 集群 / 实例 / 统计。"""
from rest_framework import serializers

from .models import Department, Cluster, DBInstance, InstanceStatistics


class DepartmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Department
        fields = ["id", "name", "code", "owner", "created_at", "updated_at"]
        read_only_fields = ["id", "created_at", "updated_at"]


class ClusterSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Cluster
        fields = [
            "id", "name", "department", "department_name", "db_type",
            "vip", "created_at", "updated_at",
        ]
        read_only_fields = ["id", "department_name", "created_at", "updated_at"]


class DBInstanceSerializer(serializers.ModelSerializer):
    cluster_name = serializers.CharField(source="cluster.name", read_only=True)
    department_name = serializers.CharField(
        source="cluster.department.name", read_only=True
    )
    # 密码只在创建/更新时写入（write_only），读取只返回脱敏占位
    password = serializers.CharField(
        write_only=True, required=False, allow_blank=True,
        style={"input_type": "password"},
    )
    password_masked = serializers.CharField(read_only=True)

    class Meta:
        model = DBInstance
        fields = [
            "id", "name", "cluster", "cluster_name", "department_name",
            "host", "port", "db_type", "username",
            "password", "password_masked",
            "status", "remark", "last_rotated_at", "next_rotate_at",
            "created_at", "updated_at",
        ]
        read_only_fields = [
            "id", "cluster_name", "department_name", "password_masked",
            "last_rotated_at", "next_rotate_at", "created_at", "updated_at",
        ]

    def create(self, validated_data):
        password = validated_data.pop("password", None)
        instance = DBInstance(**validated_data)
        if password:
            instance.set_password(password)
        instance.save()
        return instance

    def update(self, instance, validated_data):
        password = validated_data.pop("password", None)
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        if password:
            instance.set_password(password)
        instance.save()
        return instance


class InstanceStatisticsSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    cluster_name = serializers.CharField(source="cluster.name", read_only=True)

    class Meta:
        model = InstanceStatistics
        fields = [
            "id", "stat_date", "department", "department_name",
            "cluster", "cluster_name", "instance_count", "created_at",
        ]
        read_only_fields = ["id", "department_name", "cluster_name", "created_at"]

"""视图：部门/集群/实例 CRUD + TCP 探测 API + 统计查询。"""
import socket

from django.utils import timezone
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Department, Cluster, DBInstance, InstanceStatistics
from .serializers import (
    DepartmentSerializer,
    ClusterSerializer,
    DBInstanceSerializer,
    InstanceStatisticsSerializer,
)

TCP_TIMEOUT = 3  # 秒


def probe_tcp(host: str, port: int, timeout: int = TCP_TIMEOUT) -> dict:
    """探测某个主机 TCP 端口是否可达。

    返回包含 reachable / error / latency_ms 的字典，供 API 与 Celery 复用。
    """
    result = {"host": host, "port": port, "reachable": False, "latency_ms": None, "error": None}
    start = timezone.now()
    try:
        with socket.create_connection((host, port), timeout=timeout):
            result["reachable"] = True
    except socket.timeout:
        result["error"] = "连接超时"
    except socket.gaierror:
        result["error"] = "DNS域名解析失败"
    except ConnectionRefusedError:
        result["error"] = "连接被拒绝"
    except OSError as exc:                  # 其他网络异常，如网络不可达、主机不可达等
        result["error"] = str(exc)
    finally:
        elapsed = (timezone.now() - start).total_seconds() * 1000
        # 延迟毫秒数
        result["latency_ms"] = round(elapsed, 2)
    return result


class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all()
    serializer_class = DepartmentSerializer


class ClusterViewSet(viewsets.ModelViewSet):
    queryset = Cluster.objects.select_related("department").all()
    serializer_class = ClusterSerializer
    filterset_fields = ["department", "db_type"]                # viewset 按部门和数据库类型过滤集群列表


class DBInstanceViewSet(viewsets.ModelViewSet):
    queryset = DBInstance.objects.select_related(
        "cluster__department"
    ).all()
    serializer_class = DBInstanceSerializer
    filterset_fields = ["cluster", "status", "db_type"]

    @action(detail=True, methods=["post"])
    def probe(self, request, pk=None):
        """POST /api/instances/{id}/probe/ 探测实例 TCP 端口是否可达。"""
        instance = self.get_object()                           # 找到对应的实例
        result = probe_tcp(instance.host, instance.port)
        result["instance_id"] = instance.id
        result["instance_name"] = instance.name
        return Response(result, status=status.HTTP_200_OK)



class InstanceStatisticsViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = InstanceStatistics.objects.select_related(
        "department", "cluster"
    ).all()
    serializer_class = InstanceStatisticsSerializer
    filterset_fields = ["stat_date", "department", "cluster"]



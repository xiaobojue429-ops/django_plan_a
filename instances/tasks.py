"""Celery 周期任务：
1. 每 12 小时随机轮换每个实例的密码并加密记录；
2. 每天 00:00 按部门 × 集群维度统计实例数量并写入数据库。
"""
import logging
import secrets
import string

from celery import shared_task
from django.utils import timezone

logger = logging.getLogger(__name__)

# 随机密码字符集：字母 + 数字 + 部分符号
PASSWORD_ALPHABET = string.ascii_letters + string.digits + "!@#$%^&*"
PASSWORD_LENGTH = 20
ROTATE_INTERVAL_HOURS = 12


def generate_random_password(length: int = PASSWORD_LENGTH) -> str:
    """生成高强度随机密码。"""
    return "".join(secrets.choice(PASSWORD_ALPHABET) for _ in range(length))


@shared_task
def rotate_all_passwords():
    """轮换所有实例的密码，加密记录，并更新轮换时间戳。"""
    from .models import DBInstance

    now = timezone.now()
    next_at = now + timezone.timedelta(hours=ROTATE_INTERVAL_HOURS)

    instances = DBInstance.objects.all()
    rotated = 0
    for instance in instances:
        raw = generate_random_password()
        # 加密记录（单向哈希 + 随机 salt）
        instance.set_password(raw)
        instance.last_rotated_at = now
        instance.next_rotate_at = next_at
        # 批量更新密码相关字段
        instance.save(
            update_fields=["password_hash", "last_rotated_at", "next_rotate_at"]
        )
        rotated += 1
        
        logger.info("rotated password for instance=%s (%s:%s)",
                    instance.id, instance.host, instance.port)

    return {"rotated": rotated}


@shared_task
def daily_statistics(stat_date=None):
    """按 部门 × 集群 维度统计实例数量并入库。

    使用 update_or_create，重复执行不会产生重复记录。
    """
    from .models import DBInstance, Cluster, Department, InstanceStatistics

    if stat_date is None:
        stat_date = timezone.localdate()

    # 从实例侧聚合：cluster -> 实例数
    from django.db.models import Count

    # group by cluster_id, cluster__department_id，统计每个集群的实例数量
    rows = (
        DBInstance.objects.values("cluster_id", "cluster__department_id")
        .annotate(cnt=Count("id"))
    )

    created = updated = 0
    for row in rows:
        # row: {"cluster_id": 1, "cluster__department_id": 2, "cnt": 10}
        department = Department.objects.get(pk=row["cluster__department_id"])
        cluster = Cluster.objects.get(pk=row["cluster_id"])
        
        _, was_created = InstanceStatistics.objects.update_or_create(
            stat_date=stat_date,
            department=department,
            cluster=cluster,
            defaults={"instance_count": row["cnt"]},
        )
        if was_created:
            created += 1
        else:
            updated += 1

    return {"stat_date": str(stat_date), "created": created, "updated": updated}

"""填充演示数据：部门 -> 集群 -> 实例，并生成一份统计快照。

用法：
    python manage.py seed
    python manage.py seed --departments 3 --instances-per-cluster 4
"""
import random

from django.core.management.base import BaseCommand
from django.utils import timezone

from instances.models import Department, Cluster, DBInstance
from instances.tasks import daily_statistics

DB_TYPES = ["mysql", "postgres", "redis", "mongodb", "oracle"]
HOST_PREFIXES = ["10.0.{}.{}", "172.16.{}.{}", "192.168.{}.{}"]


class Command(BaseCommand):
    help = "填充数据库实例管理系统演示数据"

    def add_arguments(self, parser):
        parser.add_argument("--departments", type=int, default=3, help="部门数量")
        parser.add_argument("--clusters-per-dept", type=int, default=2, help="每个部门集群数")
        parser.add_argument("--instances-per-cluster", type=int, default=3, help="每个集群实例数")

    def handle(self, *args, **options):
        n_dept = options["departments"]
        n_cluster = options["clusters_per_dept"]
        n_inst = options["instances_per_cluster"]

        if DBInstance.objects.exists():
            self.stdout.write(self.style.WARNING("已有数据，跳过填充（如需重置请删除 db.sqlite3 后 migrate）"))
            return

        total_instances = 0
        dept_names = ["研发部", "运维部", "数据部", "产品部", "财务部", "风控部"]
        cluster_suffixes = ["订单集群", "用户集群", "日志集群", "缓存集群", "报表集群", "交易集群"]

        for i in range(n_dept):
            dept = Department.objects.create(
                name=dept_names[i % len(dept_names)],
                code=f"D{i+1:02d}",
                owner=f"负责人{i+1}",
            )
            for j in range(n_cluster):
                cluster = Cluster.objects.create(
                    name=f"{dept_names[i % len(dept_names)]}-{cluster_suffixes[j % len(cluster_suffixes)]}",
                    department=dept,
                    db_type=DB_TYPES[(i + j) % len(DB_TYPES)],
                    vip=f"{random.choice(HOST_PREFIXES).format(random.randint(1, 254), random.randint(1, 254))}",
                )
                for k in range(n_inst):
                    host = random.choice(HOST_PREFIXES).format(
                        random.randint(1, 254), random.randint(1, 254)
                    )
                    inst = DBInstance.objects.create(
                        name=f"{cluster.name}-实例{k+1}",
                        cluster=cluster,
                        host=host,
                        port=random.choice([3306, 5432, 6379, 27017, 1521]),
                        db_type=cluster.db_type,
                        username=random.choice(["root", "admin", "app_user", "reader"]),
                        status=random.choice(["running", "running", "running", "stopped", "maintenance"]),
                    )
                    inst.set_password(f"Init-{random.randint(10000, 99999)}-Pwd!")
                    inst.save(update_fields=["password_hash"])
                    total_instances += 1

        # 生成一份当日统计快照
        stat = daily_statistics()
        self.stdout.write(self.style.SUCCESS(
            f"填充完成：部门 {n_dept}，集群 {n_dept * n_cluster}，实例 {total_instances}"
        ))
        self.stdout.write(self.style.SUCCESS(
            f"统计快照：{stat['stat_date']} 创建 {stat['created']} 条"
        ))

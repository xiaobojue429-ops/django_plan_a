"""多表模型：部门 Department -> 集群 Cluster -> 实例 DBInstance（含外键）。

密码字段使用 Django 内置的 PasswordHasher 进行单向哈希 + 随机 salt 加密存储，
轮换后旧密码不可逆，满足“加密记录”的安全要求。
"""
from django.db import models
from django.contrib.auth.hashers import make_password


class Department(models.Model):
    """部门"""
    name = models.CharField("部门名称", max_length=64, unique=True)
    code = models.CharField("部门编码", max_length=32, unique=True, blank=True, null=True)
    owner = models.CharField("负责人", max_length=64, blank=True, default="")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        db_table = "department"
        ordering = ["id"]

    def __str__(self):
        return self.name


class Cluster(models.Model):
    """数据库集群（归属于某个部门）"""
    name = models.CharField("集群名称", max_length=64, unique=True)
    department = models.ForeignKey(
        Department,
        on_delete=models.PROTECT,       # 有集群引用时禁止删部门
        related_name="clusters",
        verbose_name="所属部门",
    )
    db_type = models.CharField(
        "数据库类型",
        max_length=16,
        choices=[
            ("mysql", "MySQL"),
            ("postgres", "PostgreSQL"),
            ("redis", "Redis"),
            ("mongodb", "MongoDB"),
            ("oracle", "Oracle"),
        ],
        default="mysql",
    )
    vip = models.CharField("集群 VIP", max_length=64, blank=True, default="")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        db_table = "cluster"
        ordering = ["id"]

    def __str__(self):
        return f"{self.department.name}/{self.name}"


class DBInstance(models.Model):
    """数据库实例（归属于某个集群）"""
    STATUS_CHOICES = [
        ("running", "运行中"),
        ("stopped", "已停止"),
        ("maintenance", "维护中"),
    ]

    name = models.CharField("实例名称", max_length=64)
    cluster = models.ForeignKey(
        Cluster,
        on_delete=models.PROTECT,
        related_name="instances",
        verbose_name="所属集群",
    )
    host = models.CharField("主机地址(IP/域名)", max_length=128)
    port = models.PositiveIntegerField("端口", default=3306)
    db_type = models.CharField(
        "数据库类型",
        max_length=16,
        default="mysql",
        blank=True,
    )
    username = models.CharField("账号", max_length=64, default="root")

    # 密码：只存哈希（含随机 salt），永不存明文
    password_hash = models.CharField(
        "密码哈希", max_length=255, blank=True, default=""
    )
    # 轮换相关
    last_rotated_at = models.DateTimeField("上次轮换时间", null=True, blank=True)
    next_rotate_at = models.DateTimeField("下次轮换时间", null=True, blank=True)

    status = models.CharField(
        "状态", max_length=16, choices=STATUS_CHOICES, default="running"
    )
    remark = models.TextField("备注", blank=True, default="")
    created_at = models.DateTimeField("创建时间", auto_now_add=True)
    updated_at = models.DateTimeField("更新时间", auto_now=True)

    class Meta:
        db_table = "db_instance"
        ordering = ["id"]
        # 同一集群内实例名唯一
        unique_together = [("cluster", "name")]

    def __str__(self):
        return f"{self.cluster.name}/{self.name}"

    # ---- 密码操作 ----
    def set_password(self, raw_password: str) -> None:
        """加密存储密码（单向哈希 + 随机 salt）。"""
        self.password_hash = make_password(raw_password)

    def check_password(self, raw_password: str) -> bool:
        """校验明文密码是否与存储哈希匹配。"""
        from django.contrib.auth.hashers import check_password as _check

        return _check(raw_password, self.password_hash)

    @property
    def password_masked(self) -> str:
        """用于 API 返回的脱敏占位，绝不暴露哈希。"""
        return "******" if self.password_hash else ""


class InstanceStatistics(models.Model):
    """每日 00:00 按 部门 × 集群 维度统计的实例数量快照。"""
    stat_date = models.DateField("统计日期")
    department = models.ForeignKey(
        Department, on_delete=models.CASCADE, related_name="statistics"
    ) 
    cluster = models.ForeignKey(
        Cluster, on_delete=models.CASCADE, related_name="statistics"
    )
    instance_count = models.PositiveIntegerField("实例数量", default=0)
    created_at = models.DateTimeField("统计时间", auto_now_add=True)

    class Meta:
        db_table = "instance_statistics"
        ordering = ["-stat_date", "department_id", "cluster_id"]
        
        # 联合唯一约束
        unique_together = [("stat_date", "department", "cluster")]          

    def __str__(self):
        return f"{self.stat_date} {self.department.name}/{self.cluster.name}: {self.instance_count}"

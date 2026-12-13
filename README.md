
## 安装与运行

```bash
cd dbmanager
pip install -r requirements.txt

# 迁移
python manage.py makemigrations instances
python manage.py migrate

# 启动 Django
python manage.py runserver

# 启动 Celery Worker（另开终端）
celery -A config worker -l info

# 启动 Celery Beat 调度器（另开终端）
celery -A config beat -l info
```

## API 说明

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET/POST | `/api/departments/` | 部门列表 / 创建 |
| GET/PUT/DELETE | `/api/departments/{id}/` | 部门详情 / 更新 / 删除 |
| GET/POST | `/api/clusters/` | 集群列表 / 创建 |
| GET/PUT/DELETE | `/api/clusters/{id}/` | 集群详情 / 更新 / 删除 |
| GET/POST | `/api/instances/` | 实例列表 / 创建 |
| GET/PUT/DELETE | `/api/instances/{id}/` | 实例详情 / 更新 / 删除 |
| POST | `/api/instances/{id}/probe/` | **TCP 端口探测** |
| GET | `/api/statistics/` | 每日统计查询 |

### 创建实例示例

```bash
curl -X POST http://127.0.0.1:8000/api/instances/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "订单主库",
    "cluster": 1,
    "host": "10.0.0.1",
    "port": 3306,
    "username": "root",
    "password": "InitialPwd123"
  }'
```

### TCP 探测示例

```bash
curl -X POST http://127.0.0.1:8000/api/instances/1/probe/
# => {"host":"10.0.0.1","port":3306,"reachable":false,"latency_ms":3002.1,"error":"连接超时",...}
```


1. **多表模型 + 外键**：`Department` ← `Cluster` ← `DBInstance`（`on_delete=PROTECT`），
   另有 `InstanceStatistics` 统计表关联部门与集群。
2. **CRUD + 主动探测 API**：DRF `ModelViewSet` 提供完整增删改查；
   `/api/instances/{id}/probe/` 用 `socket.create_connection` 探测 TCP 端口可达性，
   返回 `reachable / latency_ms / error`。
3. **周期任务 + 敏感字段加密**：Celery Beat 每 12h 触发 `rotate_all_passwords`，
   用 `secrets` 生成随机密码，`make_password`（PBKDF2 + 随机 salt）加密入库，绝不存明文。
4. **每日 00:00 多维度统计入库**：`crontab(hour=0, minute=0)` 触发 `daily_statistics`，
   按 部门 × 集群 聚合实例数量，`update_or_create` 幂等写入 `InstanceStatistics`。
5. **请求耗时中间件**：`RequestTimingMiddleware` 用 `time.perf_counter()` 计时，
   写日志并回传 `X-Request-Duration-Ms` 响应头。

## 运行测试

```bash
python manage.py test instances
```

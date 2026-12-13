"""Celery 配置入口。"""
import os

from celery import Celery

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

app = Celery("dbmanager")
app.config_from_object("django.conf:settings", namespace="CELERY")

# 自动发现各 app 下的 tasks.py
app.autodiscover_tasks()

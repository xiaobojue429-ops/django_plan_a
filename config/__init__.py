# Celery app 导入点，确保 Django 启动时加载 celery
from .celery import app as celery_app

__all__ = ("celery_app",)

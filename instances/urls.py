from rest_framework.routers import DefaultRouter

from . import views

router = DefaultRouter()
router.register("departments", views.DepartmentViewSet, basename="department")
router.register("clusters", views.ClusterViewSet, basename="cluster")
router.register("instances", views.DBInstanceViewSet, basename="instance")
router.register("statistics", views.InstanceStatisticsViewSet, basename="statistics")

urlpatterns = router.urls

from netbox.api.routers import NetBoxRouter

from .views import DocumentViewSet, FolderViewSet

app_name = 'netbox_folders-api'

router = NetBoxRouter()
router.register('folders', FolderViewSet)
router.register('documents', DocumentViewSet)

urlpatterns = router.urls

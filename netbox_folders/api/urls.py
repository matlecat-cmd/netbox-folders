from netbox.api.routers import NetBoxRouter

from .views import DocumentTypeViewSet, DocumentViewSet, FolderViewSet

app_name = 'netbox_folders-api'

router = NetBoxRouter()
router.register('document-types', DocumentTypeViewSet)
router.register('folders', FolderViewSet)
router.register('documents', DocumentViewSet)

urlpatterns = router.urls

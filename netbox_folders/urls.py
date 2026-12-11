from django.urls import include, path

from utilities.urls import get_model_urls

from . import views  # noqa: F401  (enregistre les vues)

urlpatterns = (
    path('document-types/', include(get_model_urls('netbox_folders', 'documenttype', detail=False))),
    path('document-types/<int:pk>/', include(get_model_urls('netbox_folders', 'documenttype'))),
    path('folders/', include(get_model_urls('netbox_folders', 'folder', detail=False))),
    path('folders/<int:pk>/', include(get_model_urls('netbox_folders', 'folder'))),
    path('documents/', include(get_model_urls('netbox_folders', 'document', detail=False))),
    path('documents/<int:pk>/', include(get_model_urls('netbox_folders', 'document'))),
)

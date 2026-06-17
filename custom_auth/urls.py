from django.urls import path, include
from rest_framework.routers import DefaultRouter
from custom_auth.views import (
    RegisterView,
    LoginView,
    LogoutView,
    ProfileView,
    AdminAccessRuleViewSet,
    MockDocumentView,
    MockReportView
)

router = DefaultRouter()
router.register('rules', AdminAccessRuleViewSet, basename='admin-rules')

urlpatterns = [
    path('auth/register/', RegisterView.as_view(), name='register'),
    path('auth/login/', LoginView.as_view(), name='login'),
    path('auth/logout/', LogoutView.as_view(), name='logout'),
    path('auth/profile/', ProfileView.as_view(), name='profile'),
    
    path('admin/', include(router.urls)),
    
    path('business/documents/', MockDocumentView.as_view(), name='business-documents'),
    path('business/reports/', MockReportView.as_view(), name='business-reports'),
]

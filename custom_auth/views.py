import secrets
from datetime import timedelta
from django.utils import timezone as django_timezone
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status, viewsets
from rest_framework.permissions import AllowAny

from custom_auth.models import User, UserSession, AccessRule
from custom_auth.permissions import CustomAccessControlPermission
from custom_auth.serializers import (
    UserRegisterSerializer,
    UserSerializer,
    LoginSerializer,
    AccessRuleSerializer
)

class RegisterView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = UserRegisterSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.save()
            return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LoginView(APIView):
    permission_classes = [AllowAny]

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            token = secrets.token_hex(32)
            expires_at = django_timezone.now() + timedelta(days=1)
            session = UserSession.objects.create(
                token=token,
                user=user,
                expires_at=expires_at
            )
            return Response({
                'token': token,
                'expires_at': expires_at,
                'user': UserSerializer(user).data
            }, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class LogoutView(APIView):
    def post(self, request):
        session = request.auth
        if session:
            session.delete()
            return Response({'detail': 'Successfully logged out.'}, status=status.HTTP_200_OK)
        return Response({'detail': 'No active session found.'}, status=status.HTTP_400_BAD_REQUEST)

class ProfileView(APIView):
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data)

    def patch(self, request):
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def delete(self, request):
        user = request.user
        user.is_active = False
        user.save()
        UserSession.objects.filter(user=user).delete()
        return Response({
            'detail': 'Account successfully deleted (soft delete) and logged out.'
        }, status=status.HTTP_200_OK)

class AdminAccessRuleViewSet(viewsets.ModelViewSet):
    queryset = AccessRule.objects.all()
    serializer_class = AccessRuleSerializer
    permission_classes = [CustomAccessControlPermission]
    resource_name = 'access_rule'

class MockDocumentView(APIView):
    permission_classes = [CustomAccessControlPermission]
    resource_name = 'document'

    def get(self, request):
        mock_documents = [
            {"id": 1, "title": "Quarterly Report", "content": "Confidential financial data..."},
            {"id": 2, "title": "Security Protocol", "content": "Access control rules detailed..."}
        ]
        return Response({
            "resource": self.resource_name,
            "action": "read",
            "data": mock_documents
        }, status=status.HTTP_200_OK)

    def post(self, request):
        title = request.data.get("title", "New Document")
        return Response({
            "resource": self.resource_name,
            "action": "create",
            "message": f"Document '{title}' created successfully.",
            "data": {"id": 100, "title": title}
        }, status=status.HTTP_201_CREATED)

class MockReportView(APIView):
    permission_classes = [CustomAccessControlPermission]
    resource_name = 'report'

    def get(self, request):
        mock_reports = [
            {"id": 1, "name": "System Audit Log", "status": "Passed"},
            {"id": 2, "name": "Vulnerability Analysis", "status": "Critical Issues Found"}
        ]
        return Response({
            "resource": self.resource_name,
            "action": "read",
            "data": mock_reports
        }, status=status.HTTP_200_OK)

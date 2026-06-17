from django.utils import timezone as django_timezone
from rest_framework import authentication
from rest_framework import exceptions
from custom_auth.models import UserSession

class CustomTokenAuthentication(authentication.BaseAuthentication):
    def authenticate(self, request):
        auth_header = request.headers.get('Authorization')
        if not auth_header:
            return None

        parts = auth_header.split()
        if len(parts) != 2:
            return None

        prefix = parts[0].lower()
        if prefix not in ('token', 'bearer'):
            return None

        token = parts[1]
        try:
            session = UserSession.objects.select_related('user').get(token=token)
        except UserSession.DoesNotExist:
            raise exceptions.AuthenticationFailed('Invalid token.')

        if session.expires_at < django_timezone.now():
            session.delete()
            raise exceptions.AuthenticationFailed('Token has expired.')

        if not session.user.is_active:
            raise exceptions.AuthenticationFailed('User account is inactive or deleted.')

        return (session.user, session)

    def authenticate_header(self, request):
        return 'Token'

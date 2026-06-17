from rest_framework import permissions
from rest_framework.exceptions import NotAuthenticated, PermissionDenied
from custom_auth.models import AccessRule

class CustomAccessControlPermission(permissions.BasePermission):

    def get_resource_name(self, view):
        return getattr(view, 'resource_name', None)

    def get_action_name(self, request, view):
        if hasattr(view, 'action_name'):
            return view.action_name

        action = getattr(view, 'action', None)
        action_mapping = {
            'list': 'read',
            'retrieve': 'read',
            'create': 'create',
            'update': 'update',
            'partial_update': 'update',
            'destroy': 'delete',
        }
        if action in action_mapping:
            return action_mapping[action]

        method_mapping = {
            'GET': 'read',
            'POST': 'create',
            'PUT': 'update',
            'PATCH': 'update',
            'DELETE': 'delete',
            'OPTIONS': 'read',
            'HEAD': 'read',
        }
        return method_mapping.get(request.method, 'read')

    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            raise NotAuthenticated()

        resource_name = self.get_resource_name(view)
        if not resource_name:
            return True

        action_name = self.get_action_name(request, view)

        user_rules = AccessRule.objects.filter(
            user=request.user,
            resource_name=resource_name,
            action_name=action_name
        )
        if user_rules.exists():
            if user_rules.filter(is_allowed=False).exists():
                return False
            if user_rules.filter(is_allowed=True).exists():
                return True

        user_role_ids = request.user.user_roles.values_list('role_id', flat=True)
        role_rules = AccessRule.objects.filter(
            role_id__in=user_role_ids,
            resource_name=resource_name,
            action_name=action_name
        )
        if role_rules.exists():
            if role_rules.filter(is_allowed=False).exists():
                return False
            if role_rules.filter(is_allowed=True).exists():
                return True

        return False

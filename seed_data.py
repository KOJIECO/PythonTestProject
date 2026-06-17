import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'auth_project.settings')
django.setup()

from custom_auth.models import User, Role, UserRole, AccessRule

def seed():
    admin_role, _ = Role.objects.get_or_create(code='admin', defaults={'name': 'Администратор'})
    manager_role, _ = Role.objects.get_or_create(code='manager', defaults={'name': 'Менеджер'})
    user_role, _ = Role.objects.get_or_create(code='user', defaults={'name': 'Пользователь'})
    
    admin_user, created = User.objects.get_or_create(
        email='admin@example.com',
        defaults={
            'first_name': 'Иван',
            'last_name': 'Иванов',
            'patronymic': 'Иванович',
            'is_active': True,
            'is_staff': True
        }
    )
    if created or not admin_user.check_password('password123'):
        admin_user.set_password('password123')
        admin_user.save()

    manager_user, created = User.objects.get_or_create(
        email='manager@example.com',
        defaults={
            'first_name': 'Петр',
            'last_name': 'Петров',
            'patronymic': 'Петрович',
            'is_active': True
        }
    )
    if created or not manager_user.check_password('password123'):
        manager_user.set_password('password123')
        manager_user.save()

    regular_user, created = User.objects.get_or_create(
        email='user@example.com',
        defaults={
            'first_name': 'Сергей',
            'last_name': 'Сергеев',
            'patronymic': 'Сергеевич',
            'is_active': True
        }
    )
    if created or not regular_user.check_password('password123'):
        regular_user.set_password('password123')
        regular_user.save()

    UserRole.objects.get_or_create(user=admin_user, role=admin_role)
    UserRole.objects.get_or_create(user=manager_user, role=manager_role)
    UserRole.objects.get_or_create(user=regular_user, role=user_role)

    AccessRule.objects.all().delete()

    admin_actions = ['read', 'create', 'update', 'delete']
    admin_resources = ['access_rule', 'document', 'report']
    for res in admin_resources:
        for act in admin_actions:
            AccessRule.objects.create(role=admin_role, resource_name=res, action_name=act, is_allowed=True)

    AccessRule.objects.create(role=manager_role, resource_name='document', action_name='read', is_allowed=True)
    AccessRule.objects.create(role=manager_role, resource_name='document', action_name='create', is_allowed=True)
    AccessRule.objects.create(role=manager_role, resource_name='report', action_name='read', is_allowed=True)

    AccessRule.objects.create(role=user_role, resource_name='document', action_name='read', is_allowed=True)

if __name__ == '__main__':
    seed()

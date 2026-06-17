from django.urls import reverse
from rest_framework import status
from rest_framework.test import APITestCase
from django.utils import timezone as django_timezone
from datetime import timedelta
import secrets

from custom_auth.models import User, Role, UserRole, AccessRule, UserSession

class CustomAuthAndAccessControlTests(APITestCase):

    def setUp(self):
        self.admin_role = Role.objects.create(code='admin', name='Admin')
        self.manager_role = Role.objects.create(code='manager', name='Manager')
        self.user_role = Role.objects.create(code='user', name='User')

        self.admin_user = User.objects.create_user(
            email='admin@test.com', password='password123',
            first_name='Admin', last_name='Test'
        )
        self.manager_user = User.objects.create_user(
            email='manager@test.com', password='password123',
            first_name='Manager', last_name='Test'
        )
        self.regular_user = User.objects.create_user(
            email='user@test.com', password='password123',
            first_name='Regular', last_name='User'
        )

        UserRole.objects.create(user=self.admin_user, role=self.admin_role)
        UserRole.objects.create(user=self.manager_user, role=self.manager_role)
        UserRole.objects.create(user=self.regular_user, role=self.user_role)

        for res in ['access_rule', 'document', 'report']:
            for act in ['read', 'create', 'update', 'delete']:
                AccessRule.objects.create(role=self.admin_role, resource_name=res, action_name=act, is_allowed=True)

        AccessRule.objects.create(role=self.manager_role, resource_name='document', action_name='read', is_allowed=True)
        AccessRule.objects.create(role=self.manager_role, resource_name='document', action_name='create', is_allowed=True)
        AccessRule.objects.create(role=self.manager_role, resource_name='report', action_name='read', is_allowed=True)

        AccessRule.objects.create(role=self.user_role, resource_name='document', action_name='read', is_allowed=True)

    def login_user(self, email, password='password123'):
        response = self.client.post(reverse('login'), {'email': email, 'password': password})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        token = response.data['token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        return token

    def test_registration(self):
        url = reverse('register')
        data = {
            'email': 'newuser@test.com',
            'first_name': 'New',
            'last_name': 'User',
            'patronymic': 'Patronymic',
            'password': 'password123',
            'password_repeat': 'password123'
        }
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(User.objects.filter(email='newuser@test.com').count(), 1)

        data['email'] = 'another@test.com'
        data['password_repeat'] = 'wrongpassword'
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_login_logout(self):
        response = self.client.post(reverse('login'), {'email': 'user@test.com', 'password': 'wrongpassword'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

        token = self.login_user('user@test.com')
        self.assertTrue(UserSession.objects.filter(token=token).exists())

        response = self.client.post(reverse('logout'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertFalse(UserSession.objects.filter(token=token).exists())

    def test_profile_update_and_soft_delete(self):
        token = self.login_user('user@test.com')

        response = self.client.get(reverse('profile'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['email'], 'user@test.com')

        response = self.client.patch(reverse('profile'), {'first_name': 'UpdatedName'})
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(User.objects.get(email='user@test.com').first_name, 'UpdatedName')

        response = self.client.delete(reverse('profile'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        
        self.regular_user.refresh_from_db()
        self.assertFalse(self.regular_user.is_active)
        self.assertFalse(UserSession.objects.filter(token=token).exists())

        self.client.credentials()

        response = self.client.post(reverse('login'), {'email': 'user@test.com', 'password': 'password123'})
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

    def test_unauthenticated_access_is_401(self):
        response = self.client.get(reverse('business-documents'))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_unauthorized_access_is_403(self):
        self.login_user('user@test.com')

        response = self.client.post(reverse('business-documents'), {'title': 'New Doc'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        response = self.client.get(reverse('business-reports'))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

    def test_authorized_access_is_200(self):
        self.login_user('user@test.com')
        response = self.client.get(reverse('business-documents'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        self.client.credentials()
        self.login_user('manager@test.com')
        
        response = self.client.post(reverse('business-documents'), {'title': 'Manager Doc'})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        
        response = self.client.get(reverse('business-reports'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

    def test_admin_rules_management(self):
        self.login_user('user@test.com')
        response = self.client.get(reverse('admin-rules-list'))
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)

        self.client.credentials()
        self.login_user('admin@test.com')
        response = self.client.get(reverse('admin-rules-list'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        new_rule_data = {
            'user': self.regular_user.id,
            'resource_name': 'report',
            'action_name': 'read',
            'is_allowed': True
        }
        response = self.client.post(reverse('admin-rules-list'), new_rule_data)
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        self.client.credentials()
        self.login_user('user@test.com')
        response = self.client.get(reverse('business-reports'))
        self.assertEqual(response.status_code, status.HTTP_200_OK)

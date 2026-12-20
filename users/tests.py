from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class AdminAccessTests(TestCase):
    def test_superuser_can_list_users(self):
        admin = get_user_model().objects.create_superuser('admin', password='test-pass')
        self.client.force_login(admin)
        response = self.client.get(reverse('admin:users_user_changelist'))
        self.assertEqual(response.status_code, 200)

"""L'application mobile lit `is_read` et envoie `{"is_read": true}` : le serveur
doit lui répondre dans ces termes, sinon la pastille de la cloche ne s'efface
jamais (constaté le 16/12/2026)."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework.test import APIClient

from Mapapi.models import Notification

User = get_user_model()


class NotificationLueMobileTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='citoyen@test.com', password='testpass123', first_name='Ci', last_name='Toyen',
        )
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)
        self.notif = Notification.objects.create(user=self.user, message='Bonjour')

    def _liste(self):
        response = self.client.get(reverse('notification'))
        self.assertEqual(response.status_code, 200)
        data = response.data
        return data['results'] if isinstance(data, dict) and 'results' in data else data

    def test_liste_expose_is_read(self):
        item = self._liste()[0]
        self.assertIn('is_read', item)
        self.assertFalse(item['is_read'])

    def test_patch_envoye_par_l_app_marque_lue(self):
        url = reverse('notification-detail', kwargs={'pk': self.notif.pk})
        response = self.client.patch(url, {'is_read': True}, format='json')

        self.assertEqual(response.status_code, 200)
        self.notif.refresh_from_db()
        self.assertTrue(self.notif.read)
        self.assertTrue(self._liste()[0]['is_read'])

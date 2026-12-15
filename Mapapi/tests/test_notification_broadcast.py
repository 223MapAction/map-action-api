"""Tests des annonces envoyées à la main (NotificationBroadcast).

Le push Firebase est toujours simulé : aucun appel réseau.
"""
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from rest_framework import status
from rest_framework.test import APIClient

from Mapapi.models import (
    CITIZEN, ORG_ROLE_FIELD, Incident, Notification, NotificationBroadcast, Organisation,
)
from Mapapi.tasks import send_broadcast_push_task

User = get_user_model()


def _user(email, **extra):
    return User.objects.create_user(email=email, password='testpass123',
                                    first_name=email.split('@')[0], last_name='Test', **extra)


class BroadcastTestBase(TestCase):
    def setUp(self):
        self.admin = User.objects.create_superuser(email='super@test.com', password='testpass123',
                                                   first_name='Super', last_name='Admin')
        self.org = Organisation.objects.create(name="Org A", subdomain="org-a")
        self.other_org = Organisation.objects.create(name="Org B", subdomain="org-b")

        self.citizen_bamako = _user('awa@test.com', user_type=CITIZEN, fcm_token='jeton-awa')
        self.citizen_kati = _user('moussa@test.com', user_type=CITIZEN)
        self.citizen_deleted = _user('ancien@test.com', user_type=CITIZEN, is_deleted=True)
        self.agent_a = _user('agent-a@test.com', org_role=ORG_ROLE_FIELD,
                             organisation_member=self.org, fcm_token='jeton-agent')
        self.agent_b = _user('agent-b@test.com', org_role=ORG_ROLE_FIELD,
                             organisation_member=self.other_org)

        Incident.objects.create(title="Caniveau", description="d", zone="Bamako, Commune IV",
                                user_id=self.citizen_bamako)
        Incident.objects.create(title="Puits", description="d", zone="Kati",
                                user_id=self.citizen_kati)

        self.client = APIClient()
        self.client.force_authenticate(self.admin)

    def post(self, name, data):
        return self.client.post(reverse(name), data, format='json')


@patch('Mapapi.tasks.send_broadcast_push_task.apply_async')
class BroadcastSendTests(BroadcastTestBase):
    def test_tous_les_citoyens(self, mock_delay):
        response = self.post('notification-broadcasts', {
            'target': 'all_citizens', 'title': 'Alerte crue', 'message': 'Évitez les berges du fleuve.',
        })

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['recipients_count'], 2)  # citoyen supprimé exclu
        self.assertEqual(response.data['push_count'], 1)
        notifs = Notification.objects.filter(notif_type='announcement')
        self.assertEqual(set(notifs.values_list('user_id', flat=True)),
                         {self.citizen_bamako.id, self.citizen_kati.id})
        self.assertEqual(notifs.first().title, 'Alerte crue')
        mock_delay.assert_called_once_with(args=[response.data['id']], retry=False)

    def test_zone(self, mock_delay):
        response = self.post('notification-broadcasts', {
            'target': 'zone', 'target_value': 'commune iv', 'title': 'Salubrité', 'message': 'Journée de nettoyage samedi.',
        })

        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data['recipients_count'], 1)
        self.assertTrue(Notification.objects.filter(user=self.citizen_bamako, notif_type='announcement').exists())
        self.assertFalse(Notification.objects.filter(user=self.citizen_kati, notif_type='announcement').exists())

    def test_agents_d_une_organisation(self, mock_delay):
        response = self.post('notification-broadcasts', {
            'target': 'field_agents', 'target_value': str(self.org.id), 'title': 'Réunion', 'message': 'Point lundi 9 h.',
        })

        self.assertEqual(response.data['recipients_count'], 1)
        self.assertTrue(Notification.objects.filter(user=self.agent_a, notif_type='announcement').exists())

    def test_tous_les_agents(self, mock_delay):
        response = self.post('notification-broadcasts', {
            'target': 'field_agents', 'title': 'Réunion', 'message': 'Point lundi 9 h.',
        })

        self.assertEqual(response.data['recipients_count'], 2)

    def test_une_personne_sans_push(self, mock_delay):
        response = self.post('notification-broadcasts', {
            'target': 'user', 'target_value': str(self.citizen_kati.id), 'title': 'Merci', 'message': 'Votre signalement a aidé.',
        })

        self.assertEqual(response.data['recipients_count'], 1)
        self.assertEqual(response.data['push_count'], 0)
        mock_delay.assert_not_called()  # personne à prévenir par push

    def test_cible_vide_refusee(self, mock_delay):
        response = self.post('notification-broadcasts', {
            'target': 'zone', 'target_value': 'Tombouctou', 'title': 'T', 'message': 'M',
        })

        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(NotificationBroadcast.objects.exists())

    def test_historique(self, mock_delay):
        self.post('notification-broadcasts', {'target': 'all_citizens', 'title': 'Un', 'message': 'M'})

        response = self.client.get(reverse('notification-broadcasts'))

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data[0]['title'], 'Un')
        self.assertEqual(response.data[0]['target_label'], 'Tous les citoyens')
        self.assertEqual(response.data[0]['sender_name'], 'Super Admin')

    def test_apercu(self, mock_delay):
        response = self.post('notification-broadcasts-preview', {'target': 'all_citizens'})

        self.assertEqual(response.data, {'recipients_count': 2, 'push_count': 1})
        self.assertFalse(Notification.objects.filter(notif_type='announcement').exists())

    def test_recherche_d_une_personne(self, mock_delay):
        response = self.client.get(reverse('notification-broadcasts-recipients'), {'q': 'moussa'})

        self.assertEqual([u['id'] for u in response.data], [str(self.citizen_kati.id)])


class BroadcastPermissionTests(BroadcastTestBase):
    def test_refuse_a_un_utilisateur_ordinaire(self):
        self.client.force_authenticate(self.citizen_bamako)

        for name in ('notification-broadcasts', 'notification-broadcasts-preview'):
            response = self.post(name, {'target': 'all_citizens', 'title': 'T', 'message': 'M'})
            self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        response = self.client.get(reverse('notification-broadcasts-recipients'), {'q': 'awa'})
        self.assertEqual(response.status_code, status.HTTP_403_FORBIDDEN)
        self.assertFalse(NotificationBroadcast.objects.exists())

    def test_refuse_sans_connexion(self):
        self.client.force_authenticate(None)

        response = self.client.get(reverse('notification-broadcasts'))

        self.assertIn(response.status_code, (status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN))


class BroadcastPushTaskTests(BroadcastTestBase):
    def _broadcast(self, target='all_citizens', value=''):
        return NotificationBroadcast.objects.create(sender=self.admin, title='Alerte', message='Message',
                                                    target=target, target_value=value)

    @patch('firebase_admin._apps', {})
    @patch('firebase_admin.messaging.send_each_for_multicast')
    def test_sans_firebase_rien_n_est_envoye(self, mock_send):
        send_broadcast_push_task(str(self._broadcast().id))

        mock_send.assert_not_called()

    @patch('firebase_admin._apps', {'[DEFAULT]': object()})
    @patch('firebase_admin.messaging.send_each_for_multicast')
    def test_push_aux_jetons_de_la_cible(self, mock_send):
        mock_send.return_value = SimpleNamespace(success_count=1,
                                                 responses=[SimpleNamespace(success=True, exception=None)])

        send_broadcast_push_task(str(self._broadcast().id))

        message = mock_send.call_args[0][0]
        self.assertEqual(message.tokens, ['jeton-awa'])
        self.assertEqual(message.notification.title, 'Alerte')
        self.assertEqual(message.data['type'], 'announcement')

    @patch('firebase_admin._apps', {'[DEFAULT]': object()})
    @patch('firebase_admin.messaging.send_each_for_multicast')
    def test_jeton_invalide_retire(self, mock_send):
        from firebase_admin import messaging
        erreur = messaging.UnregisteredError('jeton inconnu', cause=None, http_response=MagicMock())
        mock_send.return_value = SimpleNamespace(success_count=0,
                                                 responses=[SimpleNamespace(success=False, exception=erreur)])

        send_broadcast_push_task(str(self._broadcast().id))

        self.citizen_bamako.refresh_from_db()
        self.assertIsNone(self.citizen_bamako.fcm_token)

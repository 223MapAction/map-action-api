"""Les e-mails doivent passer les filtres antispam : texte propre, sujet sobre,
nom de machine valide."""
from email import message_from_bytes
from pathlib import Path

from django.conf import settings
from django.core import mail
from django.core.mail.utils import DNS_NAME
from django.template.loader import render_to_string
from django.test import SimpleTestCase, override_settings

from Mapapi.Send_mails import send_email
from Mapapi.emails import configurer_nom_machine, html_en_texte, libelle_etat

MISSION = {
    'first_name': 'Awa', 'last_name': "N'Diaye", 'incident_title': 'Dépôt sauvage',
    'incident_zone': 'Kalaban Coura, Bamako', 'incident_etat': libelle_etat('taken_into_account'),
    'incident_description': 'Déchets < 2 m de la route', 'deadline': '25/12/2026 à 00:00',
    'assigned_by_name': 'Map Admin', 'organisation_name': 'Kaicedra',
}


class HtmlEnTexteTests(SimpleTestCase):
    def test_mission_sans_code_de_mise_en_forme(self):
        texte = html_en_texte(render_to_string('emails/agent_assignment_email.html', MISSION))
        self.assertTrue(texte.startswith('Nouvelle mission assignée'))
        self.assertIn("Bonjour Awa N'Diaye,", texte)
        self.assertIn('Incident : Dépôt sauvage\nZone : Kalaban Coura, Bamako\nÉtat : Pris en compte', texte)
        self.assertIn('Déchets < 2 m de la route', texte)
        self.assertIn('- Ouvrez l\'application Map Action', texte)
        self.assertNotIn('taken_into_account', texte)

    def test_aucun_modele_ne_laisse_passer_de_css(self):
        modeles = list((Path(settings.BASE_DIR) / 'template').glob('emails/*.html'))
        self.assertTrue(modeles)
        for modele in modeles:
            with self.subTest(modele=modele.name):
                texte = html_en_texte(render_to_string(f'emails/{modele.name}', {}))
                self.assertTrue(texte)
                for trace in ('font-family', 'background', '{', '}', '\n\n\n'):
                    self.assertNotIn(trace, texte)

    def test_adresse_des_liens_conservee(self):
        self.assertEqual(
            html_en_texte('<p><a class="b" href="https://a.org/?x=1&amp;y=2"><b>Ouvrir</b></a></p>'),
            'Ouvrir : https://a.org/?x=1&y=2')


class EnvoiTests(SimpleTestCase):
    def setUp(self):
        self.addCleanup(setattr, DNS_NAME, '_fqdn', getattr(DNS_NAME, '_fqdn', None))

    def test_nom_de_machine(self):
        configurer_nom_machine('', 'Map Action <contact@map-action.com>')
        self.assertEqual(DNS_NAME.get_fqdn(), 'map-action.com')
        configurer_nom_machine('api.exemple.org', 'Map Action <contact@map-action.com>')
        self.assertEqual(DNS_NAME.get_fqdn(), 'api.exemple.org')

    @override_settings(DEFAULT_FROM_EMAIL='Map Action <contact@map-action.com>')
    def test_message_complet(self):
        configurer_nom_machine('', settings.DEFAULT_FROM_EMAIL)
        send_email('Nouvelle mission assignée - Map Action',
                   'emails/agent_assignment_email.html', MISSION, 'agent@exemple.org')
        message = message_from_bytes(mail.outbox[0].message().as_bytes())
        self.assertTrue(message['Message-ID'].endswith('@map-action.com>'))
        self.assertEqual(message['Auto-Submitted'], 'auto-generated')
        texte, html = message.get_payload()
        self.assertEqual(texte.get_content_type(), 'text/plain')
        self.assertNotIn(b'font-family', texte.get_payload(decode=True))
        self.assertEqual(html.get_content_type(), 'text/html')

"""Outils communs aux e-mails envoyés par la plateforme.

Les filtres antispam comparent la version HTML d'un e-mail à sa version texte et
vérifient le nom que se donne la machine qui l'envoie. Les fonctions ci-dessous
produisent une version texte propre et un nom d'expéditeur cohérent.
"""
import re
from email.utils import parseaddr
from html import unescape

from django.core.mail.utils import DNS_NAME
from django.utils.html import escape, strip_tags

# Libellés affichés dans les e-mails à la place des codes techniques.
LIBELLES_ETAT = {
    'declared': 'Déclaré',
    'taken_into_account': 'Pris en compte',
    'in_progress': 'En cours',
    'resolved': 'Résolu',
    'resolution_prepared': 'Résolution préparée',
    'in_validation': 'Résolu (en validation)',
    'resolved_definitive': 'Résolu (définitif)',
}


def libelle_etat(etat):
    return LIBELLES_ETAT.get(etat, etat or '')


def _lien_en_texte(correspondance):
    adresse = unescape(correspondance.group('adresse')).strip()
    libelle = strip_tags(correspondance.group('libelle')).strip()
    if not adresse.startswith(('http://', 'https://')) or adresse == unescape(libelle):
        return libelle
    adresse = escape(adresse)  # strip_tags abîme les « & » non échappés
    return f'{libelle} : {adresse}' if libelle else adresse


def html_en_texte(html):
    """Version texte d'un e-mail HTML.

    `strip_tags` seul garde le contenu de <style> : l'e-mail texte commençait par
    des dizaines de lignes de CSS, et perdait l'adresse des liens.
    """
    texte = re.sub(r'<!--.*?-->', '', str(html), flags=re.DOTALL)
    texte = re.sub(r'<(head|style|script)\b.*?</\1\s*>', '', texte, flags=re.DOTALL | re.IGNORECASE)
    # Les retours à la ligne du code HTML n'ont pas de sens : seules les balises en ont.
    texte = re.sub(r'\s+', ' ', texte)
    texte = re.sub(
        r'<a\b[^>]*?\bhref=(["\'])(?P<adresse>.*?)\1[^>]*>(?P<libelle>.*?)</a\s*>',
        _lien_en_texte, texte, flags=re.IGNORECASE)
    texte = re.sub(r'<li\b[^>]*>', '\n- ', texte, flags=re.IGNORECASE)
    texte = re.sub(r'<br\s*/?>|<span class="info-row">', '\n', texte, flags=re.IGNORECASE)
    texte = re.sub(r'</(p|div|h[1-6]|tr|table|ul|ol)\s*>', '\n\n', texte, flags=re.IGNORECASE)
    texte = unescape(strip_tags(texte)).replace('\xa0', ' ')
    texte = '\n'.join(re.sub(r'[ \t]+', ' ', ligne).strip() for ligne in texte.split('\n'))
    return re.sub(r'\n{3,}', '\n\n', texte).strip()


def configurer_nom_machine(nom, expediteur):
    """Nom annoncé au serveur d'e-mails et utilisé dans le Message-ID.

    Dans Docker, Django prend l'identifiant du conteneur (ex. « 42a12ea50b69 »),
    qui n'est pas un nom de domaine : les filtres antispam le pénalisent.
    """
    nom = (nom or parseaddr(expediteur or '')[1].rpartition('@')[2]).strip()
    if nom:
        DNS_NAME._fqdn = nom

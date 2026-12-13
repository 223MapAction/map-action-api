"""Annonces envoyées à la main par un super administrateur.

Trouve les destinataires d'une cible, crée une Notification par destinataire
(écran « Notifications » de l'application, sans dépendre de Firebase) et
programme le push pour ceux qui ont un jeton FCM.
"""
import logging

from django.db import transaction
from django.db.models import Q

from Mapapi.models import (
    BROADCAST_ALL_CITIZENS, BROADCAST_FIELD_AGENTS, BROADCAST_USER, BROADCAST_ZONE,
    CITIZEN, ORG_ROLE_FIELD, Notification, NotificationBroadcast, User,
)

logger = logging.getLogger(__name__)

ANNOUNCEMENT_TYPE = 'announcement'


class BroadcastTargetError(ValueError):
    """Cible invalide ou incomplète (message en français, affichable tel quel)."""


def resolve_recipients(target, target_value=''):
    """Utilisateurs actifs visés par une cible. Lève BroadcastTargetError."""
    value = (target_value or '').strip()
    users = User.objects.filter(is_active=True, is_deleted=False)

    if target == BROADCAST_ALL_CITIZENS:
        # Citoyens : comptes « citizen » qui ne sont membres d'aucune organisation
        # (ni administrateur, ni agent de bureau, ni agent de terrain).
        return users.filter(user_type=CITIZEN, is_superuser=False).filter(
            Q(org_role__isnull=True) | Q(org_role='')
        )

    if target == BROADCAST_ZONE:
        if not value:
            raise BroadcastTargetError("Indiquez la zone (commune, quartier, ville…).")
        # Personnes ayant signalé au moins un incident dont la zone contient ce texte.
        return users.filter(
            user_incident__zone__icontains=value,
            user_incident__is_deleted=False,
        ).distinct()

    if target == BROADCAST_FIELD_AGENTS:
        agents = users.filter(org_role=ORG_ROLE_FIELD)
        if value:
            agents = agents.filter(organisation_member_id=value)
        return agents

    if target == BROADCAST_USER:
        if not value:
            raise BroadcastTargetError("Choisissez la personne à notifier.")
        return users.filter(pk=value)

    raise BroadcastTargetError("Cible inconnue.")


def preview(target, target_value=''):
    """Nombre de destinataires, et combien recevront aussi un push."""
    recipients = resolve_recipients(target, target_value)
    return {
        'recipients_count': recipients.count(),
        'push_count': recipients.exclude(fcm_token__isnull=True).exclude(fcm_token='').count(),
    }


def send_broadcast(sender, target, target_value, title, message):
    """Crée l'annonce et ses notifications, puis programme le push.

    Retourne le NotificationBroadcast créé. Lève BroadcastTargetError si la cible
    ne vise personne.
    """
    title = (title or '').strip()
    message = (message or '').strip()
    if not title or not message:
        raise BroadcastTargetError("Le titre et le message sont obligatoires.")

    recipients = list(resolve_recipients(target, target_value).only('id', 'fcm_token'))
    if not recipients:
        raise BroadcastTargetError("Aucun destinataire pour cette cible.")

    with transaction.atomic():
        broadcast = NotificationBroadcast.objects.create(
            sender=sender,
            title=title,
            message=message,
            target=target,
            target_value=(target_value or '').strip(),
            recipients_count=len(recipients),
            push_count=sum(1 for user in recipients if user.fcm_token),
        )
        Notification.objects.bulk_create(
            [
                Notification(
                    user=user,
                    message=message,
                    notif_type=ANNOUNCEMENT_TYPE,
                    custom_title=title,
                )
                for user in recipients
            ],
            batch_size=1000,
        )

    if broadcast.push_count:
        from Mapapi.tasks import send_broadcast_push_task
        try:
            # retry=False : si la file de tâches est injoignable, on échoue
            # vite au lieu de bloquer la page d'envoi.
            send_broadcast_push_task.apply_async(args=[str(broadcast.id)], retry=False)
        except Exception as exc:  # le push est un bonus : l'annonce reste enregistrée
            logger.warning("programmation du push de l'annonce %s échouée: %s", broadcast.id, exc)

    return broadcast

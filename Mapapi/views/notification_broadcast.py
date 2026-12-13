"""Annonces envoyées à la main : réservées au super administrateur."""
from django.db.models import Q
from drf_spectacular.utils import extend_schema
from rest_framework import serializers, status
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from ..models import BROADCAST_TARGETS, NotificationBroadcast, User
from ..roles import is_super_admin
from ..services.notification_broadcast import BroadcastTargetError, preview, send_broadcast

__all__ = [
    'NotificationBroadcastView',
    'NotificationBroadcastPreviewView',
    'NotificationBroadcastRecipientSearchView',
]


class IsSuperAdmin(BasePermission):
    message = "Réservé au super administrateur."

    def has_permission(self, request, view):
        return is_super_admin(request.user)


class BroadcastTargetSerializer(serializers.Serializer):
    target = serializers.ChoiceField(choices=BROADCAST_TARGETS)
    target_value = serializers.CharField(required=False, allow_blank=True, default='', max_length=255)


class BroadcastCreateSerializer(BroadcastTargetSerializer):
    title = serializers.CharField(max_length=120)
    message = serializers.CharField(max_length=255)


class NotificationBroadcastSerializer(serializers.ModelSerializer):
    target_label = serializers.CharField(source='get_target_display', read_only=True)
    sender_name = serializers.SerializerMethodField()

    class Meta:
        model = NotificationBroadcast
        fields = ['id', 'title', 'message', 'target', 'target_label', 'target_value',
                  'recipients_count', 'push_count', 'sender_name', 'created_at']

    def get_sender_name(self, obj):
        if not obj.sender:
            return None
        return f"{obj.sender.first_name} {obj.sender.last_name}".strip() or obj.sender.email


class NotificationBroadcastView(APIView):
    """GET : historique des 100 dernières annonces. POST : envoyer une annonce."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    @extend_schema(tags=['Notifications'], summary='Historique des annonces envoyées',
                   responses={200: NotificationBroadcastSerializer(many=True)})
    def get(self, request):
        broadcasts = NotificationBroadcast.objects.select_related('sender')[:100]
        return Response(NotificationBroadcastSerializer(broadcasts, many=True).data)

    @extend_schema(tags=['Notifications'], summary='Envoyer une annonce',
                   description=(
                       "Crée une notification pour chaque destinataire de la cible (écran "
                       "« Notifications » de l'application) et envoie un push à ceux qui ont "
                       "un jeton FCM, si Firebase est configuré. Super administrateur seulement."
                   ),
                   request=BroadcastCreateSerializer,
                   responses={201: NotificationBroadcastSerializer})
    def post(self, request):
        data = BroadcastCreateSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            broadcast = send_broadcast(
                sender=request.user,
                target=data.validated_data['target'],
                target_value=data.validated_data['target_value'],
                title=data.validated_data['title'],
                message=data.validated_data['message'],
            )
        except BroadcastTargetError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(NotificationBroadcastSerializer(broadcast).data, status=status.HTTP_201_CREATED)


class NotificationBroadcastPreviewView(APIView):
    """Nombre de destinataires d'une cible, avant l'envoi."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    @extend_schema(tags=['Notifications'], summary="Aperçu des destinataires d'une annonce",
                   request=BroadcastTargetSerializer)
    def post(self, request):
        data = BroadcastTargetSerializer(data=request.data)
        data.is_valid(raise_exception=True)
        try:
            counts = preview(data.validated_data['target'], data.validated_data['target_value'])
        except BroadcastTargetError as exc:
            return Response({'detail': str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(counts)


class NotificationBroadcastRecipientSearchView(APIView):
    """Recherche d'une personne (nom, téléphone ou courriel), 20 résultats au plus."""
    permission_classes = [IsAuthenticated, IsSuperAdmin]

    @extend_schema(tags=['Notifications'], summary='Chercher un destinataire')
    def get(self, request):
        query = (request.query_params.get('q') or '').strip()
        if len(query) < 2:
            return Response([])
        users = (
            User.objects.filter(is_active=True, is_deleted=False)
            .filter(Q(first_name__icontains=query) | Q(last_name__icontains=query)
                    | Q(phone__icontains=query) | Q(email__icontains=query))
            .order_by('first_name', 'last_name')[:20]
        )
        return Response([
            {
                'id': str(user.id),
                'name': f"{user.first_name} {user.last_name}".strip(),
                'phone': user.phone,
                'user_type': user.user_type,
                'has_push': bool(user.fcm_token),
            }
            for user in users
        ])

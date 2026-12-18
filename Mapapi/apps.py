from django.apps import AppConfig


class MapapiConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'Mapapi'

    def ready(self):
        from django.conf import settings
        from . import signals
        from .firebase_app import init_firebase
        init_firebase()
        from .emails import configurer_nom_machine
        configurer_nom_machine(settings.EMAIL_HELO_NAME, settings.DEFAULT_FROM_EMAIL)

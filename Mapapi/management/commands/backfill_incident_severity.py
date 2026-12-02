from django.core.management import BaseCommand

from Mapapi.models import Incident, severity_from_impact_score


class Command(BaseCommand):
    help = (
        "Resynchronise Incident.severity à partir du global_impact_score de la "
        "prédiction liée, pour les incidents analysés avant l'introduction de "
        "cette synchronisation automatique (cf. tasks.analyze_incident_with_model_task)."
    )

    def add_arguments(self, parser):
        parser.add_argument(
            "--dry-run", action="store_true",
            help="N'écrit rien, affiche seulement ce qui serait changé.",
        )

    def handle(self, *args, **options):
        dry_run = options["dry_run"]
        qs = Incident.objects.select_related("prediction").filter(
            prediction__global_impact_score__isnull=False
        )

        updated = 0
        unchanged = 0
        for incident in qs.iterator():
            new_severity = severity_from_impact_score(incident.prediction.global_impact_score)
            if not new_severity or incident.severity == new_severity:
                unchanged += 1
                continue
            updated += 1
            self.stdout.write(
                f"incident={incident.pk} severity {incident.severity!r} -> {new_severity!r} "
                f"(global_impact_score={incident.prediction.global_impact_score})"
            )
            if not dry_run:
                incident.severity = new_severity
                incident.save(update_fields=["severity"])

        verb = "seraient mis à jour" if dry_run else "mis à jour"
        self.stdout.write(self.style.SUCCESS(
            f"{updated} incident(s) {verb}, {unchanged} déjà à jour."
        ))

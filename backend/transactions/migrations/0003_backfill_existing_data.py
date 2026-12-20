"""
Mise à niveau d'une base Djib Expresse existante (données d'origine conservées) :
  * chaque ancienne transaction reçoit une référence (reçu, API mobile) ;
  * les alertes déjà « résolues » dans l'ancien écran gardent cet état
    (statut « escalated » = traitées hors du nouveau circuit, notes explicites).
"""
import secrets

from django.db import migrations


def forwards(apps, schema_editor):
    Transaction = apps.get_model("transactions", "Transaction")
    AnomalyAlert = apps.get_model("transactions", "AnomalyAlert")
    for t in Transaction.objects.filter(reference__isnull=True).only("pk"):
        t.reference = "DX" + secrets.token_hex(5).upper()
        t.save(update_fields=["reference"])
    AnomalyAlert.objects.filter(is_resolved=True, status="open").update(
        status="escalated", notes="Résolue dans l'ancien Centre de Contrôle (avant la mise à niveau MLOps).")


class Migration(migrations.Migration):
    dependencies = [("transactions", "0002_anomalyalert_analyst_anomalyalert_assessment_and_more")]
    operations = [migrations.RunPython(forwards, migrations.RunPython.noop)]

from django.db import migrations


def create_cm_role(apps, schema_editor):
    Role = apps.get_model('accounts', 'Role')
    Role.objects.get_or_create(
        nom='community_manager',
        defaults={'label': 'Gestionnaire de Communauté', 'point': 20}
    )


def reverse_cm_role(apps, schema_editor):
    Role = apps.get_model('accounts', 'Role')
    Role.objects.filter(nom='community_manager').delete()


class Migration(migrations.Migration):

    dependencies = [
        ('accounts', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(create_cm_role, reverse_cm_role),
    ]

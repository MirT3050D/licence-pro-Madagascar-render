# Generated for CommunityManagerCommission and Depense cleanup

import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('sales', '0007_depense'),
        ('clients', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='CommunityManagerCommission',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('taux_commission', models.DecimalField(decimal_places=2, default=20.0, max_digits=5, verbose_name='Taux de commission sur marge (%)')),
                ('date_debut', models.DateField(default=django.utils.timezone.now, verbose_name="Date d'application (à partir de)")),
                ('is_active', models.BooleanField(default=True, verbose_name='Actif')),
                ('notes', models.TextField(blank=True, null=True, verbose_name='Notes / Description')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('provenances', models.ManyToManyField(blank=True, related_name='cm_commissions', to='clients.provenance', verbose_name='Provenances éligibles')),
            ],
            options={
                'verbose_name': 'Commission Gestionnaire de Communauté',
                'verbose_name_plural': 'Commissions Gestionnaire de Communauté',
                'db_table': 'community_manager_commission',
            },
        ),
        migrations.DeleteModel(
            name='Depense',
        ),
    ]

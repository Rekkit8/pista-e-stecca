# Aggiunge marche e campi descrittivi e tecnici ai prodotti.
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("shop", "0001_initial")]

    operations = [
        migrations.CreateModel(
            name="Marca",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("nome", models.CharField(max_length=80, unique=True)),
                ("slug", models.SlugField(unique=True)),
                ("paese", models.CharField(max_length=60)),
                ("bandiera", models.CharField(blank=True, max_length=8)),
                ("sito_url", models.URLField(max_length=300)),
                ("logo_url", models.URLField(blank=True, max_length=500)),
                ("descrizione", models.TextField(blank=True)),
                ("ordine", models.PositiveSmallIntegerField(default=0)),
            ],
            options={"ordering": ["ordine", "nome"]},
        ),
        migrations.AddField(
            model_name="prodotto", name="caratteristiche",
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name="prodotto", name="codice_prodotto",
            field=models.CharField(blank=True, max_length=40),
        ),
        migrations.AddField(
            model_name="prodotto", name="fonte_url",
            field=models.URLField(blank=True, max_length=500),
        ),
        migrations.AddField(
            model_name="prodotto", name="foto_url",
            field=models.URLField(blank=True, max_length=500),
        ),
        migrations.AddField(
            model_name="prodotto", name="nota_disciplina",
            field=models.CharField(blank=True, max_length=240),
        ),
        migrations.AddField(
            model_name="prodotto", name="marca",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="prodotti", to="shop.marca"),
        ),
    ]

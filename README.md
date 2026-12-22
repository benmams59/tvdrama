# TV Drama Analytics : plateforme de données de bout en bout

Capstone Big Data Analytics, FASI Master, UPC 2026. **Travail du Groupe 11.** Titulaire : Professeur Mukenze N.J.

## 1. Problématique
Une plateforme de streaming (ou un producteur) veut orienter ses investissements dans les séries dramatiques.

- Comment le volume d'épisodes dramatiques évolue-t-il dans le temps ?
- Quels genres associés (Crime, Romance, Comedy...) dominent ?
- Lesquels sont les mieux notés ?

**KPIs** : épisodes par année, note moyenne (moyenne des épisodes notés), part des épisodes notés.

## 2. Données
[IMDb Non-Commercial Datasets](https://developer.imdb.com/non-commercial-datasets/) : `title.basics`, `title.episode`, `title.ratings`, actualisés chaque jour.
Usage personnel et non commercial uniquement. Information courtesy of IMDb (https://www.imdb.com). Used with permission.
Les données ne sont pas redistribuées dans ce dépôt.

Périmètre : séries et mini-séries dont les genres contiennent `Drama`, épisodes datés de 1950 à 2026, hors contenu adulte.

## 3. Architecture

```mermaid
flowchart LR
  A[IMDb TSV.gz] -->|Airflow| B[Parquet local]
  B --> C[(GCS Bronze)]
  C --> D[(BigQuery raw)]
  D -->|dbt| E[staging]
  E --> F[dim_series / fact_episodes / dim_date]
  F --> G[Streamlit]
  T[Terraform] -.-> C
  T -.-> D
```

| Couche | Choix | Raison |
|---|---|---|
| IaC et conteneurs | Terraform, Docker Compose | Environnement reproductible |
| Orchestration | Airflow (batch hebdomadaire) | La source est un export par fichiers, le streaming n'apporte rien ici |
| Data Lake | GCS, Parquet Snappy | Format colonnaire compact |
| Entrepôt | BigQuery | Partitionnement et clustering natifs |
| Transformation | dbt | Tests, lignage, documentation |
| BI | Streamlit | Versionné avec le code |

## 4. Modèle en étoile
- `fact_episodes` : grain = un épisode. Mesures : note, votes, durée.
- `dim_series` : titre, format, genre associé, note de la série.
- `dim_date` : année et décennie (IMDb ne fournit que l'année).

**Partitionnement** par année de `release_date` : les analyses filtrent et regroupent par période.
**Clustering** par `secondary_genre` puis `series_id` : filtre principal du dashboard, puis clé de jointure.
Le genre est recopié dans la table de faits pour permettre ce clustering.

Limite : une série ayant plusieurs genres associés n'est classée que dans un seul, selon l'ordre de priorité défini dans `dim_series.sql`.

## 5. Qualité et fiabilité
- Tests dbt : `unique`, `not_null`, `relationships`, `accepted_values`, plage des notes (1 à 10).
- Test pytest de la conversion TSV vers Parquet, et CI GitHub Actions.
- Idempotence : fichiers et objets écrasés, tables chargées en `WRITE_TRUNCATE`.
- Résilience : 3 retries par tâche, un seul run actif à la fois.

## 6. Reproduction

### Cloner le dépôt
```bash
git clone https://github.com/benmams59/tv_drama.git
cd tv_drama
```

### 6.1 Démo locale sans cloud (données fictives)
```bash
python -m venv .venv && source .venv/bin/activate
make install
make demo          # http://localhost:8501
```

### 6.2 Déploiement réel sur GCP
Prérequis : Docker, Terraform >= 1.5, `gcloud`, Python 3.11, un projet GCP **avec facturation activée**
(le mode sandbox de BigQuery fait expirer les partitions anciennes). Prévoir au moins 4 Go de RAM pour Docker.

1. Créer un compte de service avec les rôles `Storage Admin`, `BigQuery Data Editor` et `BigQuery Job User`.
   Enregistrer sa clé dans `keys/sa.json` (ignorée par Git). Sous Linux : `chmod 644 keys/sa.json`.
2. `cp .env.example .env`, puis renseigner le projet et le bucket (`<projet>-tvdrama-lake`).
3. Authentifier Terraform : `export GOOGLE_APPLICATION_CREDENTIALS=$PWD/keys/sa.json`
4. `make infra`
5. `make up`. Interface Airflow : http://localhost:8080, utilisateur `admin`, mot de passe affiché par
   `docker compose exec airflow cat standalone_admin_password.txt`
6. `make run` et attendre que toutes les tâches soient vertes.
7. `make dashboard`
8. `make docs` génère le lignage dbt dans `docs/dbt/` ; l'ouvrir avec `python -m http.server -d docs/dbt 8001`.

Nettoyage : `make down` puis `make destroy`.

### 6.3 Dashboard public (Streamlit Community Cloud)
Déployer `dashboard/app.py`. La version publique doit disposer des variables `DATA_SOURCE=bigquery` et
`GCP_PROJECT_ID`, ainsi que d'identifiants Google en lecture seule configurés dans les secrets.
Sans cela, utiliser le script de démarrage en une ligne : `make dashboard`.

## 7. Structure
```
orchestration/  DAG Airflow, script d'ingestion, Dockerfile
terraform/      bucket GCS et datasets BigQuery
dbt/            staging, marts, tests
dashboard/      application Streamlit
config/         générateur d'échantillon fictif
tests/          pytest
docs/           captures (lignage, dashboard)
```

## 8. Lecture des résultats
| Visuel | Question traitée |
|---|---|
| Épisodes par année | Comment la production évolue-t-elle ? |
| Volume par genre associé | Quels genres dominent ? |
| Note moyenne par genre associé | Lesquels sont les mieux notés ? |

L'année en cours peut être incomplète. Une note moyenne doit être lue avec le volume d'épisodes du genre.

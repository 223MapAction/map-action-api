<p align="center">
	
  <img src="https://dashboard.map-action.com/static/media/logo.ff03b7a9.png" width="100" alt="">
</p>
<p align="center">
    <h1 align="center">Map Action Api</h1>
</p>
<p align="center">
    <em>Comprehensive solution for managing and visualizing environment-related incidents.</em>
</p>
<p align="center">
	<a href="https://uptime.betterstack.com/?utm_source=status_badge"><img src="https://uptime.betterstack.com/status-badges/v3/monitor/2w4i0.svg" alt="Better Stack uptime"></a>
	<img src="https://img.shields.io/github/license/223MapAction/map-action-api?style=flat-square&amp;logo=opensourceinitiative&amp;logoColor=white&amp;color=0080ff" alt="License">
	<img src="https://img.shields.io/github/last-commit/223MapAction/map-action-api?style=flat-square&amp;logo=git&amp;logoColor=white&amp;color=0080ff" alt="Last Commit">
	<img src="https://img.shields.io/github/languages/top/223MapAction/map-action-api?style=flat-square&amp;color=0080ff" alt="Top Language">
	<img src="https://img.shields.io/github/languages/count/223MapAction/map-action-api?style=flat-square&amp;color=0080ff" alt="Language Count">
</p>
<p align="center">
		<em>Developed with the software and tools below.</em>
</p>
<p align="center">
	<img src="https://img.shields.io/badge/Django-092E20.svg?style=flat-square&amp;logo=Django&amp;logoColor=white" alt="Django">
	<img src="https://img.shields.io/badge/Postgres-336791.svg?style=flat-square&amp;logo=PostgreSQL&amp;logoColor=white" alt="Postgres">
	<img src="https://img.shields.io/badge/Redis-DC382D.svg?style=flat-square&amp;logo=Redis&amp;logoColor=white" alt="Redis">
	<img src="https://img.shields.io/badge/Celery-37814A.svg?style=flat-square&amp;logo=Celery&amp;logoColor=white" alt="Celery">
	<br>
	<img src="https://img.shields.io/badge/Python-3776AB.svg?style=flat-square&amp;logo=Python&amp;logoColor=white" alt="Python">
	<img src="https://img.shields.io/badge/Docker-2496ED.svg?style=flat-square&amp;logo=Docker&amp;logoColor=white" alt="Docker">
	<img src="https://img.shields.io/badge/GitHub%20Actions-2088FF.svg?style=flat-square&amp;logo=GitHub-Actions&amp;logoColor=white" alt="GitHub Actions">
	<img src="https://img.shields.io/badge/Pytest-0A9EDC.svg?style=flat-square&amp;logo=Pytest&amp;logoColor=white" alt="Pytest">
</p>

## Table of Contents

-   [Overview](#overview)
-   [Technologies](#technologies)
-   [Features](#features)
-   [System Architecture](#system-architecture)
-   [Setup](#setup)
-   [Contribute to the project](#contribute-to-the-project)
-   [Authors](#authors)
-   [Licensing](#licensing)
-   [Developer Documentation](#developer-documentation)
-   [DPG Assessment](#dpg-assessment)

## Overview

Mapapi (Map Action API) is a comprehensive solution that combines a robust API. This project is designed to manage and visualize environment-related incidents efficiently and effectively.

## Technologies

-   **Django**: Used to build the backend for Map Action mobile app and dashboard.
-   **Supabase**: Used to store users data and incidents reported
-   **Celery**: Used as an asynchronous task queue/job
-   **Redis**: Used as a message broker for Celery and for caching.

## Features

-   **API**: Provides endpoints for managing and retrieving data on environment-related incidents.
-   **Asynchronous Task Processing**: Uses Celery and Redis to handle background tasks efficiently.
-   **Database Management**: Utilizes Supabase for robust data storage and querying capabilities.

## System Architecture

![System Architecture Diagram](system_arch.png)

## Setup

This section lets someone unfamiliar with Map Action run the API on their own machine.

#### Prerequisites

-   Docker and Docker Compose.
-   A **PostgreSQL** database (version 14 or later). The local Docker setup does not start one: use a local
    PostgreSQL server, a container, or any hosted PostgreSQL (Map Action uses Supabase in production).

#### 1. Clone the repository

```bash
git clone https://github.com/223MapAction/map-action-api.git
cd map-action-api
```

#### 2. Configure the environment

```bash
cp .env.example .env
```

Then edit `.env`. Only the variables below are required to start the API; every other variable enables an
optional integration and can stay empty.

| Variable | Required | Purpose |
|---|---|---|
| `SECRET_KEY` | Yes | Django secret key (any long random string). |
| `ALLOWED_HOSTS` | Yes | Host names the API answers to, e.g. `localhost,127.0.0.1`. |
| `DB_HOST`, `PORT`, `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD` | Yes | PostgreSQL connection. |
| `DB_SSLMODE` | For a local database | Defaults to `require` (hosted databases). Set `disable` for a local PostgreSQL without TLS. |
| `DJANGO_SUPERUSER_USERNAME`, `DJANGO_SUPERUSER_EMAIL`, `DJANGO_SUPERUSER_PASSWORD`, `DJANGO_SUPERUSER_FIRST_NAME`, `DJANGO_SUPERUSER_LAST_NAME` | No | Used to create the first administrator without prompts (step 4). |
| `MODEL_DEPLOY_ANALYZE_URL`, `MODEL_DEPLOY_CHAT_URL` | No | Address of a running [`map-action-ai-service`](https://github.com/223MapAction/map-action-ai-service). Without it, incidents are stored and managed normally, without AI analysis. |
| `ANDROID_CLIENT_ID`, `IOS_CLIENT_ID`, `WEB_CLIENT_ID`, `WEB_CLIENT_SECRET` | No | Google sign-in. Email and password sign-in works without them. |
| `FCM_CREDENTIALS_PATH` or `FCM_CREDENTIALS_JSON` | No | Push notifications through Firebase Cloud Messaging. |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `USE_SUPABASE_STORAGE` | No | Store uploaded files in Supabase Storage. Default: local disk. |
| `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER` | No | Voice reporting by phone (IVR), see [IVR_README.md](IVR_README.md). |
| `SENTRY_DSN` and other `SENTRY_*` | No | Error monitoring, see [API observability](docs/observability.md). |

`.env` is never committed.

#### 3. Build and run the containers

```bash
docker compose -f docker-compose.local.yml up --build
```

This starts the API server, Nginx, Redis, a Celery worker and Celery beat. At start-up the API waits for the
database, then applies the migrations.

The API is then available at `http://localhost/MapApi/`, and its OpenAPI schema is in
[`schema.yml`](schema.yml).

#### 4. Create the first administrator

```bash
docker compose -f docker-compose.local.yml exec api-server python3 manage.py createsuperuser
```

A Django superuser gets the `super_admin` role on the
[dashboard](https://github.com/223MapAction/map-action-dashboard), which gives access to every page (see
[`Mapapi/roles.py`](Mapapi/roles.py)). Other accounts and organizations are then created through the API or the Django admin
(`http://localhost/admin/`).

#### Stop the services

```bash
docker compose -f docker-compose.local.yml down
```

#### Run the tests

```bash
docker compose -f docker-compose.local.yml exec api-server pytest
```

#### The other components

| Component | Role | Required |
|---|---|---|
| [`map-action-dashboard`](https://github.com/223MapAction/map-action-dashboard) | Web tool for organizations | No, but it is the main client |
| [`map-action-mobile`](https://github.com/223MapAction/map-action-mobile) | Reporting app for citizens and field agents | No |
| [`map-action-ai-service`](https://github.com/223MapAction/map-action-ai-service) | Image analysis and assistant | No |

## Contribute to the project

Map Action is an open source project. Fell free to fork the source and contribute with your features. Please follow our [contribution guidelines](CONTRIBUTING.md).

## Authors

Our code squad : A7640S & immerSIR

## Licensing

This project was built under the [GNU Affero General Public License](LICENSE).

## Developer Documentation

For more detailed information, please refer to the [Developer Documentation](https://223mapaction.github.io/map-action-api/).

Production logging, Sentry activation, privacy controls, cost defaults, and
smoke-test instructions are documented in [API observability](docs/observability.md).

## DPG Assessment

For a detailed assessment of the project's compliance with the Digital Public Goods Standard, please see the [DIGITAL PUBLIC GOODS STANDARD ASSESSMENT](DPG_ASSESSMENT.md). This document outlines our alignment with sustainable development goals, open licensing, and more.

# Digital Public Goods Standard — Self-assessment of Map Action

Last updated: 13 December 2026.

This document assesses **Map Action** against the nine indicators of the
[Digital Public Goods Standard](https://digitalpublicgoods.net/standard/). It covers the whole platform, which
is made of four repositories:

| Repository | Role |
|---|---|
| [map-action-api](https://github.com/223MapAction/map-action-api) | Back end: Django REST API, database, notifications |
| [map-action-ai-service](https://github.com/223MapAction/map-action-ai-service) | Analysis service: photo classification, impact estimate, assistant |
| [map-action-dashboard](https://github.com/223MapAction/map-action-dashboard) | Web dashboard for the organisations that handle incidents |
| [map-action-mobile](https://github.com/223MapAction/map-action-mobile) | Mobile app for citizens and field agents |

Map Action lets citizens report environmental and water-related problems (illegal dumping, blocked drains,
polluted water points, flooding…) with a photo and a location. Public services and partner organisations then
receive, analyse and handle these reports.

## 1. Relevance to the Sustainable Development Goals

- **SDG 6, Clean water and sanitation:** reports of polluted water points, stagnant waste water and blocked drains.
- **SDG 11, Sustainable cities and communities:** solid waste management and urban sanitation.
- **SDG 3, Good health and well-being:** each report is analysed for the population and the health facilities exposed.
- **SDG 13, Climate action:** flooding and other climate-related incidents are recorded and located, which helps identify recurring hotspots.

The platform is deployed in Mali in support of the national environment and sanitation services.

## 2. Use of an approved open licence

All four repositories are released under the **GNU Affero General Public License v3.0 (AGPL-3.0)**, an
OSI-approved licence. Each repository has a `LICENSE` file and states its licence in its README.

## 3. Clear ownership

Map Action is owned and maintained by **Kaicedra Consulting SAS** (Bamako, Mali), which publishes it under the
[223MapAction](https://github.com/223MapAction) GitHub organisation. Contact: contact@map-action.com.

## 4. Platform independence

Map Action has **no mandatory closed dependency**. The core of the platform runs on open-source components
only: Django, PostgreSQL, Redis, Celery, FastAPI, React with MapLibre GL and OpenStreetMap, React Native with
Expo. Every component is packaged with Docker and runs on Linux, Windows or macOS.

Our own deployment uses some third-party services. Each one is optional, or can be replaced by an open
alternative through configuration only, with no change to the code:

| Component | Service in our deployment | Without it / open alternative |
|---|---|---|
| Photo classification | Google Gemini API | `VISION_PROVIDER=openai_compatible`: any self-hosted open model (Qwen2.5-VL, Gemma 3, LLaVA via Ollama or vLLM). With no model, incidents are still recorded, classified as "other". See [vision-engine.md](https://github.com/223MapAction/map-action-ai-service/blob/main/docs/vision-engine.md). |
| Chat assistant | DeepSeek API | `DEEPSEEK_API_URL`: any OpenAI-compatible server, including a self-hosted open model. Without it, only the assistant is unavailable. |
| Satellite context | Google Earth Engine | `SATELLITE_PROVIDER=open`: Sentinel-2, ESA WorldCover and Copernicus DEM open data, no account needed; `none` disables it. See [satellite-source.md](https://github.com/223MapAction/map-action-ai-service/blob/main/docs/satellite-source.md). |
| Google sign-in (mobile) | Clerk | Optional. Without a key, the button is hidden and email/password sign-in remains. |
| Push notifications | Firebase Cloud Messaging | `EXPO_PUBLIC_FIREBASE_ENABLED=false`. Notifications remain in the app's notification list, served by the API. |
| SMS verification codes | Orange Mali SMS API | Optional. Without it, SMS verification is disabled. |
| Voice reporting (IVR) | Twilio (not used in our deployment) | Optional module, disabled by default. |
| Base maps | OpenStreetMap (default); Mapbox optional | MapLibre GL with a configurable, self-hostable tile server. |
| File storage | Supabase Storage (open source) | Local disk by default (`USE_SUPABASE_STORAGE=false`). |
| Error monitoring | Sentry | Optional; disabled when `SENTRY_DSN` is empty. Personal data is removed before sending. |

## 5. Documentation

- API documentation site: https://223mapaction.github.io/map-action-api/
- Analysis service documentation site: https://223mapaction.github.io/map-action-ai-service/
- Interactive API reference (OpenAPI): https://api.map-action.com/MapApi/schema/swagger-ui/
- Installation and configuration: the README of each repository, with a table of every environment variable.
- Contribution guides: `CONTRIBUTING.md`.

## 6. Mechanism for extracting data and content

All data is available through the REST API in JSON, an open format. The API is described by an OpenAPI schema
(https://api.map-action.com/MapApi/api/schema/). Access is controlled by role: an organisation reads the
incidents within its area of responsibility. The database is PostgreSQL, which can be exported with standard
open tools (`pg_dump`). Photos, videos and voice notes are stored as standard files (JPEG, PNG, MP4, M4A).

## 7. Privacy and applicable laws

**Privacy policy**, in French and English, version 1.2 of 13 December 2026:

- https://map-action.com/confidentialite/
- https://map-action.com/en/privacy/

**Applicable law.** Processing follows Mali's Law No. 2013-015 of 21 May 2013 on the protection of personal data.
The processing was the subject of requests for prior authorisation filed with Mali's Personal Data Protection
Authority (APDP), references **DAU-2024-0034/APDP** (database) and **DAU-2024-0035/APDP** (Map Action application).

**What the policy covers:**

- the data collected, the purposes and the legal basis (consent and public-interest mission);
- the retention period of each category of data;
- the rights of access, correction and deletion, with a 30-day answer, and the right to complain to the APDP;
- every technical service provider, the data each one receives and its country, including the transfers
  outside Mali (France, United Kingdom, United States, China);
- the automated analysis of photos: its results are decision aids that organisations can correct; no decision
  about a person is made automatically and no user profiling takes place;
- the protection of minors.

**Privacy by design in the software:**

- **Anonymous reporting:** a citizen can report an incident without an account; no identifying data is sent.
- **Data minimisation:** the analysis services receive only the photo (classification), the coordinates (satellite,
  maps, weather) or the incident context (assistant), never the identity of the person who reported.
- **Access control:** permissions by role, checked by the API; the dashboard keeps nothing on disk.
- **Logs:** passwords, tokens, emails, phone numbers and coordinates are masked; error reports are optional.
- **Account deletion:** on request, reports are kept without any link to the person's identity.

## 8. Adherence to standards and best practices

- Automated test suites: pytest for the API and the analysis service, Vitest for the dashboard. The dashboard's
  continuous integration runs its tests, linting (ESLint), dependency audit (`npm audit`) and build on every pull request.
- REST API described with OpenAPI 3.
- Open geospatial standards: WGS 84 coordinates, OpenStreetMap data, Cloud Optimized GeoTIFF and STAC for satellite data.
- Containerised deployment with Docker.
- Code of conduct, contribution guides and a security policy (`SECURITY.md`).

## 9. Do no harm by design

- **Data privacy and security:** see indicator 7.
- **Inappropriate and illegal content:** the Terms of Use forbid it; reports can be flagged to abus@map-action.com
  and are handled with priority, in particular any content involving children.
- **Protection of minors:** the platform is not intended for people under 18; no image showing an identifiable
  minor is ever released publicly.
- **Protection of reporters:** anonymous reporting is available, and the identity of the person who reported is
  never sent to the analysis services. Public images carry no data identifying their author.
- **Reliability of automated analysis:** the AI results are presented as suggestions; the organisations handling
  an incident make the decisions and can correct them.

# Installation Guide

This section provides instructions on how to install and set up the Mapapi project using Docker.

## Prerequisites

-   Docker
-   Docker Compose

## Installation Steps

1. **Clone the Repository**: Clone the repository to your local machine using the following command:

    ```bash
    git clone https://github.com/223MapAction/map-action-api.git
    ```

2. **Navigate to the Project Directory**: Move into the project directory:

    ```bash
    cd map-action-api
    ```

3. **Build and Run the Containers**: Use Docker Compose to build and run the services:

    ```bash
    cp .env.example .env   # then fill in the required variables
    docker compose -f docker-compose.local.yml up --build
    ```

    This command will build the Docker images and start the containers for the application, including the API server, Nginx, Redis and Celery. A PostgreSQL database must be available separately.

    The full list of required and optional variables, and how to create the first administrator, is in the [README](https://github.com/223MapAction/map-action-api#setup).

4. **Access the Application**: Once the containers are up and running, the API is available at `http://localhost/MapApi/`.

5. **Stopping the Services**: To stop the running services, use:

    ```bash
    docker compose -f docker-compose.local.yml down
    ```

This setup leverages Docker to manage dependencies and services, ensuring a consistent environment across different systems.

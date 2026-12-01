# Settle Backend

Django REST API for the Settle platform.

## Run with Docker Compose

1. Copy `.env.example` to `.env` and adjust the settings for your environment.
2. From this directory, run:

   ```sh
   docker compose up --build
   ```

The API is available at `http://localhost:8001` by default. Local environment
settings, uploaded media, and collected static files are not tracked by Git.

Do not use development settings or example credentials in production.

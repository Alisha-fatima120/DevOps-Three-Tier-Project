# 3-Tier Docker Project

This project demonstrates a 3-tier web application built using Docker, consisting of a frontend, backend, and MySQL database.

## Table of Contents

- [Description](#description)
- [Features](#features)
- [Technologies Used](#technologies-used)
- [Getting Started](#getting-started)
- [Usage](#usage)
- [Contributing](#contributing)
- [License](#license)

## Description

This project showcases a Dockerized 3-tier web application: Basta, a practice online shop for
students, with an admin dashboard under `/admin`. It includes a Flask-based frontend, a Flask-based backend, and a MySQL database.

## Features

- Shop with search, categories, product pages, cart, accounts and orders.
- Admin dashboard with user management and live status.
- Separation of concerns using a 3-tier architecture.
- Dockerized application for consistent deployment.

## Technologies Used

- Docker
- Flask (Frontend and Backend)
- MySQL
- HTML/CSS (Frontend)

## Getting Started

1. Clone this repository to your local machine.
2. Navigate to the root directory of the project.

## Usage

1. Make sure you have Docker installed.
2. Build the Docker images for the services:

   ```bash
   docker-compose build
   ```

## Unit Tests

The unit tests in `tests/unit` check the backend and frontend code without a database.
`ci/unit_test.sh` runs them in the pipeline and creates the coverage report for SonarQube.

## Automated Browser Tests

Selenium tests check the running application in headless Chrome. They run in the
Jenkins pipeline after each deployment. See [tests/selenium](tests/selenium/README.md).

## Code Quality

SonarQube Cloud analyzes the source code in the Jenkins pipeline before the images are
scanned and pushed. The settings are in `sonar-project.properties`. The access token is
kept in Jenkins Credentials under the ID `sonarcloud-token`.

## Python Dependencies

`requirements.in` in each application and test folder lists the packages the code uses. `requirements.txt`
is the lock file with exact versions and checksums. After changing `requirements.in`, run:

```
pip-compile --strip-extras --generate-hashes --no-emit-index-url -o requirements.txt requirements.in
```

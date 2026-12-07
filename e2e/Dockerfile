# syntax=docker/dockerfile:1.29.0@sha256:572cebbc2b15e6f84c077742952674889cb63cd5e9b80abdffcbe587b6f19183
# Browser smoke test runner (packet 015). `make e2e-dev` builds it with a unique tag and removes
# the tag after the run. It holds Playwright, Chromium with its system libraries, and certutil.
# The base image is a pinned Node 22 image, as in the root Dockerfile. Dependabot updates the two
# files in separate PRs (packet 016).
FROM node:22.23.5-trixie-slim@sha256:f0960f8dc047f358e3fb428f36ccba21732194fa5f0cac849f401e63e62fb9e6
# certutil builds the NSS database that trusts the throwaway CA of the run.
RUN apt-get update \
    && apt-get install --yes --no-install-recommends libnss3-tools \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /e2e
COPY package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
# Chromium only, the full browser in new headless mode, not the headless shell: the headless
# shell has no back-forward cache (BackForwardCacheDisabledForDelegate), so the Back test of
# N-017 needs the full browser (packet 015 review round 2). --with-deps installs its libraries.
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright
RUN npx playwright install --with-deps --no-shell chromium \
    && rm -rf /var/lib/apt/lists/*
COPY playwright.config.ts run-tests.sh forward.mjs ./
COPY tests ./tests
# The run script sets the user to the host user, so the failure files belong to the developer.
USER 1000:1000
ENTRYPOINT ["sh", "/e2e/run-tests.sh"]

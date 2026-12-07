FROM node:22-bookworm-slim AS build
WORKDIR /app
ENV DJANGO_API_ORIGIN=http://backend:8000
RUN apt-get update \
    && apt-get install -y --no-install-recommends python3 make g++ \
    && rm -rf /var/lib/apt/lists/*
COPY package*.json ./
RUN npm ci
COPY . .
RUN npm run build

FROM node:22-bookworm-slim AS runtime
WORKDIR /app
ENV NODE_ENV=production HOST=0.0.0.0 PORT=3000
ENV DJANGO_API_ORIGIN=http://backend:8000 NUXT_DJANGO_API_ORIGIN=http://backend:8000
COPY --from=build --chown=node:node /app/.output ./.output
RUN chown node:node /app
USER node
CMD ["node", ".output/server/index.mjs"]

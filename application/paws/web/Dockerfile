# SecondBowl frontend image. Build from the repository root:
#   docker build -f web/Dockerfile -t secondbowl-web ./web
FROM node:22-slim AS deps
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci

FROM node:22-slim AS build
WORKDIR /app
COPY --from=deps /app/node_modules ./node_modules
COPY . .
ARG API_URL=http://api:8000
ENV API_URL=$API_URL NEXT_TELEMETRY_DISABLED=1
RUN npm run build

FROM node:22-slim AS run
WORKDIR /app
ARG API_URL=http://api:8000
# API_URL is needed at runtime by serverGet() and next.config rewrites; build-stage
# ENV alone does not survive a multi-stage image build.
ENV NODE_ENV=production NEXT_TELEMETRY_DISABLED=1 PORT=3000 API_URL=$API_URL
COPY --from=build /app/package.json ./package.json
COPY --from=build /app/node_modules ./node_modules
COPY --from=build /app/.next ./.next
COPY --from=build /app/public ./public
COPY --from=build /app/next.config.mjs ./next.config.mjs
RUN useradd --create-home appuser && chown -R appuser /app
USER appuser
EXPOSE 3000
CMD ["npm", "run", "start"]

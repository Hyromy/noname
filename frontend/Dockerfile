FROM node:26-alpine AS build

WORKDIR /app

RUN npm install --global pnpm@12

COPY package.json pnpm-lock.yaml ./

RUN pnpm install --frozen-lockfile --ignore-scripts

COPY . .

ARG VITE_API_URL=/
ENV VITE_API_URL=$VITE_API_URL

RUN pnpm run build

FROM node:26-alpine AS production

WORKDIR /app

RUN npm install --global serve@14

COPY --from=build --chown=node:node /app/dist ./dist

# `serve` resolves its config relative to the served directory.
COPY --chown=node:node serve.json ./dist/serve.json

USER node

EXPOSE 3000

HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
    CMD node -e "fetch('http://127.0.0.1:3000/').then((r) => process.exit(r.ok ? 0 : 1)).catch(() => process.exit(1))"

CMD ["serve", "-s", "dist", "-l", "3000"]

# syntax=docker/dockerfile:1
# Frontend image. Only a development target exists for now (the Vite dev server).
# A production target that serves the built bundle can be added when deployment is planned.

FROM node:24-alpine AS dev

# The base image ships an unprivileged `node` user. Vite writes its cache under node_modules,
# so the working directory and dependencies belong to that user.
WORKDIR /app
RUN chown node:node /app
USER node

COPY --chown=node:node package.json package-lock.json ./
RUN --mount=type=cache,target=/home/node/.npm,uid=1000,gid=1000 npm ci

COPY --chown=node:node . .

EXPOSE 5173

# Listen on all interfaces so the published port reaches the dev server inside the container.
CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]

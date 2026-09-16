# Étape 1 : build de l'application React (Vite)
FROM node:20-slim AS build

WORKDIR /app

COPY package.json package-lock.json ./
RUN npm ci

COPY . .

# Les variables VITE_* sont figées au build (comportement standard de Vite).
ARG VITE_API_BASE_URL=http://localhost:8001
ARG VITE_WS_BASE_URL=ws://localhost:8001
ENV VITE_API_BASE_URL=$VITE_API_BASE_URL
ENV VITE_WS_BASE_URL=$VITE_WS_BASE_URL

RUN npm run build

# Étape 2 : servir les fichiers statiques avec nginx
FROM nginx:1.27-alpine

COPY --from=build /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

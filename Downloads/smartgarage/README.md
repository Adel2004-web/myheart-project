# SmartGarage — Microservices Architecture

Application de gestion de garage automobile basée sur une architecture microservices.

## Stack

| Couche        | Technologie                              |
|---------------|------------------------------------------|
| Backend       | Node.js · TypeScript · Express           |
| ORM           | Prisma                                   |
| Base de données | MySQL 8 (une DB par service)           |
| Messaging     | RabbitMQ (topic exchange)                |
| Frontend      | React 18 · TypeScript · Vite · Tailwind  |
| State         | Zustand + React Query                    |
| Infra         | Docker · Kubernetes · Istio              |

## Structure

```
smartgarage/
├── services/
│   ├── customer-service/     # Port 3001
│   ├── vehicle-service/      # Port 3002
│   ├── planning-service/     # Port 3003
│   └── notification-service/ # Port 3004
├── api-gateway/              # Port 3000
├── frontend/                 # Port 5173 (dev)
├── k8s/
│   ├── deployments/
│   ├── services/
│   └── istio/
└── docker-compose.yml
```

## Démarrage rapide (développement)

```bash
# 1. Cloner le projet
git clone <repo>
cd smartgarage

# 2. Lancer tous les services
docker compose up -d

# 3. Attendre que les services soient healthy (~30s)
docker compose ps

# 4. Appliquer les migrations Prisma
docker compose exec customer-service npx prisma migrate deploy
docker compose exec vehicle-service npx prisma migrate deploy
docker compose exec planning-service npx prisma migrate deploy
docker compose exec notification-service npx prisma migrate deploy

# 5. Accéder à l'application
# Frontend   → http://localhost:5173
# API        → http://localhost:3000
# RabbitMQ   → http://localhost:15672 (admin/admin)
# MailHog    → http://localhost:8025
```

## Login de développement

- Email : `admin@smartgarage.com`
- Mot de passe : `admin`

> ⚠️ Le mock d'auth est dans `frontend/src/pages/Auth/LoginPage.tsx`. En production, implémenter un vrai endpoint `/api/auth/login` sur le customer-service avec bcrypt + JWT.

## APIs disponibles

### Customer Service (3001)
```
GET    /api/customers          Liste paginée + recherche
GET    /api/customers/:id      Détail
POST   /api/customers          Création
PUT    /api/customers/:id      Mise à jour
DELETE /api/customers/:id      Suppression douce
```

### Vehicle Service (3002)
```
GET    /api/vehicles                    Liste (filtrable par customerId)
GET    /api/vehicles/:id                Détail + historique
POST   /api/vehicles                    Création
PUT    /api/vehicles/:id                Mise à jour
DELETE /api/vehicles/:id                Suppression
POST   /api/vehicles/:id/service-history  Ajouter intervention
```

### Planning Service (3003)
```
GET    /api/appointments                Liste (filtrable status, dates, client)
GET    /api/appointments/:id            Détail + tâches
POST   /api/appointments                Création
PUT    /api/appointments/:id            Mise à jour
PATCH  /api/appointments/:id/status     Changer statut
DELETE /api/appointments/:id            Annulation
PATCH  /api/appointments/:id/tasks/:tid Mettre à jour une tâche
```

### Notification Service (3004)
```
GET    /api/notifications               Historique des notifications
GET    /api/notifications/:id           Détail
```

## Événements RabbitMQ

| Routing key               | Publié par        | Consommé par         |
|---------------------------|-------------------|----------------------|
| `customer.created`        | customer-service  | notification-service |
| `vehicle.created`         | vehicle-service   | —                    |
| `appointment.created`     | planning-service  | notification-service |
| `appointment.in_progress` | planning-service  | notification-service |
| `appointment.completed`   | planning-service  | notification-service |
| `appointment.cancelled`   | planning-service  | notification-service |

## Déploiement Kubernetes

```bash
# Créer le namespace et appliquer les configs
kubectl apply -f k8s/services/services.yaml
kubectl apply -f k8s/deployments/deployments.yaml

# Appliquer Istio (après installation d'Istio)
kubectl apply -f k8s/istio/istio.yaml

# Vérifier
kubectl get pods -n smartgarage
kubectl get svc -n smartgarage
```

## Variables d'environnement

Chaque service lit ces variables depuis son container :

| Variable       | Description                    |
|----------------|--------------------------------|
| `DATABASE_URL` | Connection string MySQL Prisma |
| `RABBITMQ_URL` | amqp://user:pass@host:port     |
| `JWT_SECRET`   | Clé de signature JWT           |
| `PORT`         | Port d'écoute du service       |

## Développement local (sans Docker)

```bash
cd services/customer-service
cp .env.example .env      # éditer les variables
npm install
npx prisma migrate dev
npm run dev
```

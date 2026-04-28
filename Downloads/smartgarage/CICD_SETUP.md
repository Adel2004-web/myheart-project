# Guide GitLab CI/CD — SmartGarage

## 1. Créer le projet sur GitLab

```bash
# Initialiser git dans le projet
cd smartgarage
git init
git add .
git commit -m "feat: initial smartgarage microservices"

# Ajouter le remote GitLab
git remote add origin https://gitlab.com/<votre-username>/smartgarage.git
git push -u origin main
```

## 2. Variables CI/CD à configurer sur GitLab

Aller dans : **GitLab → Settings → CI/CD → Variables**

| Variable | Description | Exemple |
|---|---|---|
| `SSH_PRIVATE_KEY` | Clé SSH privée pour accéder au serveur | `-----BEGIN RSA...` |
| `STAGING_SERVER_IP` | IP du serveur staging | `192.168.1.100` |
| `STAGING_USER` | Utilisateur SSH staging | `ubuntu` |
| `PROD_SERVER_IP` | IP du serveur production | `51.15.x.x` |
| `PROD_USER` | Utilisateur SSH production | `ubuntu` |
| `MYSQL_ROOT_PASSWORD` | Mot de passe MySQL production | `StrongPass123!` |
| `JWT_SECRET` | Clé JWT production | `very_long_random_string` |
| `RABBITMQ_USER` | User RabbitMQ | `admin` |
| `RABBITMQ_PASS` | Password RabbitMQ | `StrongPass123!` |
| `SMTP_HOST` | Serveur SMTP | `smtp.gmail.com` |
| `SMTP_PORT` | Port SMTP | `587` |
| `SMTP_USER` | Email SMTP | `noreply@garage.com` |
| `SMTP_PASS` | Mot de passe SMTP | `app_password` |

## 3. Activer GitLab Container Registry

Aller dans : **GitLab → Settings → General → Visibility → Container Registry → Enable**

## 4. Structure des branches

```
main        → déploiement automatique en PRODUCTION (manuel après approbation)
develop     → déploiement automatique en STAGING
feature/*   → tests uniquement (pas de déploiement)
```

## 5. Flux du pipeline

```
Push sur develop/main
        │
        ▼
┌───────────────┐
│  STAGE: test  │ ← tests Jest tous les services en parallèle
└───────────────┘
        │ si tous passent
        ▼
┌───────────────┐
│  STAGE: build │ ← build Docker images avec cache
└───────────────┘
        │
        ▼
┌───────────────┐
│  STAGE: push  │ ← push vers GitLab Registry
└───────────────┘
        │
        ▼
┌───────────────────────┐
│  STAGE: deploy        │
│  - develop → staging  │ ← automatique
│  - main → production  │ ← manuel (bouton Play)
└───────────────────────┘
```

## 6. Préparer le serveur de déploiement

```bash
# Sur le serveur (Ubuntu)
apt update && apt install -y docker.io docker-compose-plugin

# Créer le dossier du projet
mkdir -p /opt/smartgarage
cd /opt/smartgarage

# Créer le fichier .env de production
cat > .env << 'EOF'
MYSQL_ROOT_PASSWORD=StrongPass123!
JWT_SECRET=very_long_random_string_change_this
RABBITMQ_USER=admin
RABBITMQ_PASS=StrongPass123!
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=noreply@yourdomain.com
SMTP_PASS=your_app_password
EOF

# Copier docker-compose.prod.yml sur le serveur
scp docker-compose.prod.yml user@server:/opt/smartgarage/

# Autoriser la clé SSH GitLab CI
echo "$(cat ~/.ssh/id_rsa.pub)" >> ~/.ssh/authorized_keys
```

## 7. Lancer le pipeline manuellement

```bash
# Depuis GitLab UI : CI/CD → Pipelines → Run Pipeline
# Ou via CLI :
git push origin develop   # → déclenche tests + build + deploy staging
git push origin main      # → déclenche tests + build + deploy prod (manuel)
```

## 8. Voir les résultats

- **Pipeline** : GitLab → CI/CD → Pipelines
- **Coverage** : GitLab → CI/CD → Jobs → coverage artifact
- **Registry** : GitLab → Deploy → Container Registry

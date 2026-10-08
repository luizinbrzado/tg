# Imagem única do backend: serve a API, o worker e as migrations (muda só o comando).
# Contexto de build = raiz do repositório (npm workspaces).
FROM node:22-alpine
WORKDIR /app

# Dependências primeiro (cache de camada): manifests de TODOS os workspaces + lockfile da raiz
COPY package.json package-lock.json ./
COPY backend/package.json backend/
COPY frontend/package.json frontend/
RUN npm ci --workspace=backend

COPY backend backend
WORKDIR /app/backend

# tsx executa o TypeScript direto (é o mesmo que o desenvolvimento usava)
CMD ["npx", "tsx", "src/index.ts"]

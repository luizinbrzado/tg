# Lupa

Encurtador de URLs com análise multifatorial de segurança por hop. Trabalho de Graduação (TG) — Análise e Desenvolvimento de Sistemas, FATEC Indaiatuba.

## Contribuição central

Análise individual de cada salto da cadeia de redirecionamento (score próprio por hop, agregação pelo máximo), modelo de ameaças adaptado ao Brasil, e resposta adaptativa em três níveis (bloqueio automático, fricção visual, divulgação informada).

## Estrutura do monorepo

```
backend/   API REST (Node.js + Express + TypeScript) + worker de análise (BullMQ)
frontend/  React + TypeScript + Vite
dataset/   Lupa-BR Dataset (~600 URLs brasileiras anotadas)
docs/      Documentação do modelo de ameaças e decisões do projeto
```

## Stack

Node.js/Express/TypeScript · React/TypeScript/Vite · PostgreSQL (JSONB) · BullMQ + Redis · Docker/docker-compose.

## Status

Em implementação — ver `DECISIONS.md` para o histórico de decisões e o roadmap de marcos do TG.

## Setup local

Pré-requisito: Docker Desktop (WSL2 backend) instalado e rodando.

```bash
docker compose up -d   # Postgres + Redis
npm install             # instala deps de backend/ e frontend/ (workspaces)
```

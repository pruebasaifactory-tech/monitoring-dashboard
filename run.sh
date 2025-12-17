#!/bin/bash
set -e
cd "$(dirname "$0")"
if ! command -v docker &> /dev/null; then
  echo '❌ Docker no instalado: https://docs.docker.com/get-docker/'
  exit 1
fi
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
  echo '❌ docker-compose no instalado: https://docs.docker.com/compose/install/'
  exit 1
fi
docker compose up -d --build
echo '✅ Proyecto corriendo en Docker'
docker compose ps

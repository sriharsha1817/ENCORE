FROM node:22-bookworm-slim AS ui
WORKDIR /app
COPY package*.json ./
RUN npm ci
COPY src src
COPY public public
COPY index.html vite.config.js ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && mkdir /data
COPY api.py seed.py storage.py schema.sql ./
COPY --from=ui /app/dist ./dist
ENV DB_PATH=/data/encore.sqlite
EXPOSE 8000
CMD ["sh","-c","exec python -m uvicorn api:app --host 0.0.0.0 --port ${PORT:-8000}"]

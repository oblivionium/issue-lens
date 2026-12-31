FROM node:24-bookworm-slim AS frontend-build
WORKDIR /srv/issuelens/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.12-slim
WORKDIR /srv/issuelens
COPY requirements.txt ./requirements.txt
RUN python -m pip install --no-cache-dir -r requirements.txt
COPY . ./
COPY --from=frontend-build /srv/issuelens/frontend/dist ./frontend/dist
EXPOSE 7860
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "7860"]

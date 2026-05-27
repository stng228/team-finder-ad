FROM python:3.12-slim

WORKDIR /app

# Установка зависимостей системы для PostgreSQL и Pillow
RUN apt-get update && apt-get install -y \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Копируем requirements.txt и устанавливаем зависимости
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Копируем весь проект
COPY . .

# Собираем статику (будет выполнено при запуске)
RUN python manage.py collectstatic --noinput || true

EXPOSE 8000
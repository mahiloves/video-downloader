FROM python:3.11-slim
ENV PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN pip install flask yt-dlp gunicorn
WORKDIR /app
COPY app.py .
EXPOSE 10000
CMD ["gunicorn","-b","0.0.0.0:10000","-w","1","--threads","4","-t","300","app:app"]

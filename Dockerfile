FROM python:3.13-slim
WORKDIR /proje
# Önce yalnızca bağımlılıklar: kod değişince bu katman yeniden kurulmaz
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY model ./model
COPY uygulama ./uygulama
# Uygulama root yetkisiyle çalışmasın
RUN useradd --create-home kullanici && mkdir /veri && chown kullanici /veri
USER kullanici
ENV VERITABANI=/veri/mesajlar.db PORT=8000
EXPOSE 8000
CMD ["sh", "-c", "exec uvicorn uygulama.ana:app --host 0.0.0.0 --port $PORT"]

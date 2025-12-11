# ai-service/Dockerfile
FROM python:3.11-slim

# Instala dependências do sistema
# poppler-utils: necessário para pdf2image
# libgl1, libglib2.0-0: necessário para opencv
# libzbar0: necessário para pyzbar
RUN apt-get update && apt-get install -y --no-install-recommends \
  libgl1 \
  libglib2.0-0 \
  libzbar0 \
  poppler-utils \
  && apt-get clean \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .

# Instala PyTorch CPU-only primeiro para reduzir drasticamente o tamanho da imagem
# (O padrão instala com suporte a CUDA que ocupa GBs)
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

# Instala o restante das dependências
RUN pip install --no-cache-dir -r requirements.txt

# Copia o código fonte do backend
COPY . .

# Expõe a porta
EXPOSE 8000

# Comando de execução
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
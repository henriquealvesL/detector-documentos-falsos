# frontend/Dockerfile
FROM node:22-alpine

WORKDIR /app

# Copia os arquivos de dependência do frontend
COPY package*.json ./

# Instala as dependências
RUN npm install

# Copia o código fonte
COPY . .

# Expõe a porta do Vite
EXPOSE 5173

# O "--host" é obrigatório para acessar do navegador fora do Docker
CMD ["npm", "run", "dev", "--", "--host"]
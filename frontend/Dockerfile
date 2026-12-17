# Etapa 1: compilar la interfaz.
FROM node:20-alpine AS compilacion
WORKDIR /app
COPY package*.json ./
RUN npm ci || npm install
COPY . .
# La URL de la API queda fija en el compilado.
ARG VITE_API_URL=http://localhost:8000
ENV VITE_API_URL=$VITE_API_URL
RUN npm run build

# Etapa 2: servir los archivos estáticos con nginx.
FROM nginx:1.27-alpine
COPY nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=compilacion /app/dist /usr/share/nginx/html
EXPOSE 80

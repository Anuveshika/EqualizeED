FROM node:24-alpine
ENV NODE_ENV=production PORT=8080
WORKDIR /app
COPY package.json server.mjs ./
COPY public ./public
USER node
CMD ["node", "server.mjs"]

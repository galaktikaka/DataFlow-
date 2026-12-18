FROM node:24-alpine
WORKDIR /app
ENV NODE_ENV=production HOST=0.0.0.0
COPY --chown=node:node frontend/server.mjs ./
COPY --chown=node:node frontend/public ./public
USER node
EXPOSE 3000
CMD ["node", "server.mjs"]

FROM node:22-bookworm-slim
WORKDIR /app
COPY package.json package-lock.json ./
RUN npm ci
COPY . .
ENV NEXT_TELEMETRY_DISABLED=1 NEUROSTACK_BACKEND_URL=http://backend:8000/api
RUN NEXT_PUBLIC_WAREHOUSE_DEMO=true NEUROSTACK_SITE_URL=http://localhost:3011 npm run build -- --webpack
ENV NODE_ENV=production
EXPOSE 3000
CMD ["npm", "run", "start", "--", "--hostname", "0.0.0.0", "--port", "3000"]

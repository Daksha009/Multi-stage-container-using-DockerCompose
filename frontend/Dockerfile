# STAGE 1: Build the React App
FROM node:18-alpine AS build
WORKDIR /app
COPY package.json ./
RUN npm install
COPY . .
RUN npm run build

# STAGE 2: Serve the App
FROM node:18-alpine
WORKDIR /app

# Install a lightweight static server
RUN npm install -g serve

# Copy only the compiled build from Stage 1
COPY --from=build /app/build ./build

# Create a non-root user
RUN addgroup -S appgroup && adduser -S appuser -G appgroup
USER appuser

EXPOSE 3000

# Serve the static files on port 3000
CMD ["serve", "-s", "build", "-l", "3000"]
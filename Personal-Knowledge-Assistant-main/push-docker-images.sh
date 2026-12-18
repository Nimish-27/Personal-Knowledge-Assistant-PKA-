#!/bin/bash

# Docker Push Script for Personal Knowledge Assistant
# This script pushes both backend and frontend images to Docker Hub

echo "🐳 Docker Push Script for Personal Knowledge Assistant"
echo "=================================================="

# Check if Docker is running
export DOCKER_HOST=unix:///var/run/docker.sock

if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

# Login to Docker Hub (if not already logged in)
echo "🔐 Logging in to Docker Hub..."
echo "Please enter your Docker Hub username:"
read -p "Username: " DOCKER_USERNAME
read -s -p "Password/Token: " DOCKER_PASSWORD

echo ""
docker login -u "$DOCKER_USERNAME" -p "$DOCKER_PASSWORD"

if [ $? -ne 0 ]; then
    echo "❌ Docker login failed. Please check your credentials."
    exit 1
fi

# Push Backend Image
echo "📦 Pushing backend image..."
docker push nimishgc07/personal-kb-assist:backend-latest

if [ $? -eq 0 ]; then
    echo "✅ Backend image pushed successfully!"
else
    echo "❌ Failed to push backend image"
fi

# Push Frontend Image
echo "📦 Pushing frontend image..."
docker push nimishgc07/personal-kb-assist:frontend-latest

if [ $? -eq 0 ]; then
    echo "✅ Frontend image pushed successfully!"
else
    echo "❌ Failed to push frontend image"
fi

echo ""
echo "🎉 Docker push complete!"
echo ""
echo "Your images are now available on Docker Hub:"
echo "- Backend: nimishgc07/personal-kb-assist:backend-latest"
echo "- Frontend: nimishgc07/personal-kb-assist:frontend-latest"
echo ""
echo "To use these images, update your docker-compose.yml to use these images instead of building locally."
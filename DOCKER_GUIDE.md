# Docker Deployment Guide

## Quick Start

### Using Docker Compose (Recommended)

```bash
# Clone or download all files to a directory
cd epub-translation-suite

# Build and start the container
docker-compose up -d

# View logs
docker-compose logs -f

# Stop the container
docker-compose down
```

Access the web interface at: http://localhost:5000

### Using Docker directly

```bash
# Build the image
docker build -t epub-translator .

# Run the container
docker run -d \
  --name epub-translator \
  -p 5000:5000 \
  -v epub-data:/data \
  epub-translator

# View logs
docker logs -f epub-translator

# Stop the container
docker stop epub-translator
docker rm epub-translator
```

## Unraid Deployment

### Method 1: Docker Compose (Recommended)

1. Install the "Compose Manager" plugin from Community Applications
2. Create a new stack in Compose Manager
3. Copy the contents of `docker-compose.yml`
4. Click "Compose Up"

### Method 2: Unraid Docker Template

1. Go to Docker tab in Unraid
2. Click "Add Container"
3. Configure:
   - **Name**: epub-translator
   - **Repository**: epub-translator:latest (after building locally)
   - **Network Type**: Bridge
   - **Port**: 5000 → 5000
   - **Path**: /data → /mnt/user/appdata/epub-translator
   - **Extra Parameters**: --restart=unless-stopped

4. Apply and start

### Building on Unraid

Since you'll need to build the image locally:

```bash
# SSH into your Unraid server
# Navigate to where you've placed the files
cd /mnt/user/appdata/epub-translator-build

# Build the image
docker build -t epub-translator .

# Verify it's built
docker images | grep epub-translator
```

## Configuration

### Setting API Key via Environment Variable

You can set your API key in the environment instead of entering it in the UI:

**docker-compose.yml:**
```yaml
environment:
  - ANTHROPIC_API_KEY=sk-ant-your-key-here
```

**Docker command:**
```bash
docker run -d \
  -e ANTHROPIC_API_KEY=sk-ant-your-key-here \
  -p 5000:5000 \
  -v epub-data:/data \
  epub-translator
```

### Changing Port

If port 5000 is already in use:

**docker-compose.yml:**
```yaml
ports:
  - "8080:5000"  # Access via port 8080
```

**Docker command:**
```bash
docker run -d -p 8080:5000 ...
```

## Data Persistence

All data is stored in the `/data` volume:
- `/data/uploads` - Uploaded EPUB files
- `/data/chapters` - Extracted chapter text files
- `/data/translations` - Translated chapters
- `/data/glossaries` - Saved glossaries

### Backing Up Data

```bash
# Using Docker Compose
docker-compose down
docker run --rm -v epub-data:/data -v $(pwd):/backup ubuntu tar czf /backup/epub-backup.tar.gz /data
docker-compose up -d

# Using Docker directly
docker stop epub-translator
docker run --rm -v epub-data:/data -v $(pwd):/backup ubuntu tar czf /backup/epub-backup.tar.gz /data
docker start epub-translator
```

### Restoring Data

```bash
docker-compose down
docker run --rm -v epub-data:/data -v $(pwd):/backup ubuntu tar xzf /backup/epub-backup.tar.gz -C /
docker-compose up -d
```

## Updating

```bash
# Pull latest code
git pull  # or re-download files

# Rebuild and restart
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

## Troubleshooting

### Container won't start

Check logs:
```bash
docker-compose logs
```

Common issues:
- Port 5000 already in use → Change port mapping
- Permission issues → Check volume permissions

### Can't access web interface

- Verify container is running: `docker ps`
- Check if port is accessible: `curl http://localhost:5000`
- Check firewall rules on Unraid

### Translation fails

- Verify API key is correct
- Check API usage limits in Anthropic dashboard
- Review logs: `docker-compose logs -f`

### Out of disk space

Check volume size:
```bash
docker system df -v
```

Clean up old data:
```bash
# Access container shell
docker exec -it epub-translator /bin/bash

# Remove old files
rm -rf /data/chapters/old_book
rm -rf /data/translations/old_book
```

## Resource Usage

Typical resource requirements:
- **CPU**: 1-2 cores
- **RAM**: 512MB - 1GB
- **Disk**: Depends on book sizes (typically 1-2GB per large book)

## Security Notes

1. **API Key Storage**: Never commit your API key to version control
2. **Network Access**: Consider using a reverse proxy (Nginx Proxy Manager) for HTTPS
3. **Access Control**: The app has no built-in authentication - use Unraid's access controls or a reverse proxy with auth

## Advanced Configuration

### Using Reverse Proxy (Nginx Proxy Manager)

1. In Nginx Proxy Manager, add a new Proxy Host:
   - Domain: epub.yourdomain.com
   - Scheme: http
   - Forward Hostname: epub-translator (container name)
   - Forward Port: 5000
2. Enable SSL and force HTTPS
3. Access via: https://epub.yourdomain.com

### Custom Network

```yaml
services:
  epub-translator:
    networks:
      - your-existing-network

networks:
  your-existing-network:
    external: true
```

## Performance Tips

1. **Chunk Size**: Adjust based on your needs
   - Smaller chunks (2000-3000): More API calls, more control
   - Larger chunks (5000-8000): Fewer API calls, faster, but less granular

2. **Model Selection**: Use `claude-sonnet-4-20250514` for best quality
   - Consider `claude-haiku` for faster/cheaper translations (when available)

3. **Batch Processing**: Translate multiple chapters overnight

## Getting Help

If you encounter issues:
1. Check the logs: `docker-compose logs -f`
2. Verify your setup against this guide
3. Check Anthropic API status
4. Review the GitHub issues (if available)
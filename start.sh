#!/bin/bash

echo "=========================================="
echo "  EPUB Translation Suite"
echo "=========================================="
echo ""

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if docker-compose is available
if command -v docker-compose &> /dev/null; then
    COMPOSE_CMD="docker-compose"
elif docker compose version &> /dev/null 2>&1; then
    COMPOSE_CMD="docker compose"
else
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

echo "✓ Docker found"
echo "✓ Docker Compose found"
echo ""

# Menu
echo "What would you like to do?"
echo "1) Start the application"
echo "2) Stop the application"
echo "3) View logs"
echo "4) Restart the application"
echo "5) Rebuild and restart"
echo "6) Backup data"
echo "7) Remove everything (including data)"
echo ""
read -p "Enter your choice [1-7]: " choice

case $choice in
    1)
        echo ""
        echo "Starting application..."
        $COMPOSE_CMD up -d
        echo ""
        echo "✓ Application started!"
        echo "Access it at: http://localhost:5000"
        ;;
    2)
        echo ""
        echo "Stopping application..."
        $COMPOSE_CMD down
        echo "✓ Application stopped"
        ;;
    3)
        echo ""
        echo "Showing logs (Ctrl+C to exit)..."
        $COMPOSE_CMD logs -f
        ;;
    4)
        echo ""
        echo "Restarting application..."
        $COMPOSE_CMD restart
        echo "✓ Application restarted"
        ;;
    5)
        echo ""
        echo "Rebuilding and restarting..."
        $COMPOSE_CMD down
        $COMPOSE_CMD build --no-cache
        $COMPOSE_CMD up -d
        echo "✓ Application rebuilt and started"
        ;;
    6)
        echo ""
        backup_file="epub-backup-$(date +%Y%m%d-%H%M%S).tar.gz"
        echo "Creating backup: $backup_file"
        $COMPOSE_CMD down
        docker run --rm -v epub-translation-suite_epub-data:/data -v $(pwd):/backup ubuntu tar czf /backup/$backup_file /data
        $COMPOSE_CMD up -d
        echo "✓ Backup created: $backup_file"
        ;;
    7)
        echo ""
        read -p "⚠️  This will delete ALL data including translations. Are you sure? (yes/no): " confirm
        if [ "$confirm" = "yes" ]; then
            echo "Removing everything..."
            $COMPOSE_CMD down -v
            echo "✓ Everything removed"
        else
            echo "Cancelled"
        fi
        ;;
    *)
        echo "Invalid choice"
        exit 1
        ;;
esac
# EPUB Translation Suite

A complete web-based suite for extracting and translating EPUB books using Claude API, with Docker support for easy deployment on Unraid or any Docker host.

## 🌟 Features

### Core Features
- **Web Interface**: Beautiful, modern UI for the entire workflow
- **Context Isolation**: Each translation request is completely independent - no context bleed
- **Glossary Support**: Define custom translations for names, terms, and concepts
- **Smart Chunking**: Automatically splits large chapters into manageable pieces
- **Resume Support**: Skips already-translated files if interrupted
- **Safety Checks**: Detects suspiciously long translations that might indicate context bleed
- **Progress Tracking**: Real-time progress monitoring in the web UI
- **Library Management**: View, download, and manage all your translated books

### Technical Features
- **Docker Ready**: One-command deployment with Docker Compose
- **Persistent Storage**: All data survives container restarts
- **Unraid Compatible**: Easy deployment on Unraid servers
- **API Key Security**: Optional environment variable or UI entry (never stored)
- **Batch Processing**: Translate entire books with one click

## 🚀 Quick Start

### Option 1: Docker (Recommended)

```bash
# Using the helper script
./start.sh

# Or manually with docker-compose
docker-compose up -d

# Access at http://localhost:5000
```

### Option 2: Python (Local Development)

```bash
# Install dependencies
pip install -r requirements.txt

# Run the web server
python app.py

# Access at http://localhost:5000
```

### Option 3: Command Line Tools

```bash
# Extract EPUB to chapters
python epub_to_chapters.py your_book.epub -o chapters

# Translate chapters
export ANTHROPIC_API_KEY="your-api-key"
python translate_chapters.py chapters/ -o translated/ -g glossary.json
```

## 📖 Web Interface Guide

### 1. Upload Tab
- Upload your EPUB file
- Automatic chapter extraction
- View extraction status in real-time

### 2. Translate Tab
- Select a book from your library
- Enter your Anthropic API key
- Configure translation settings:
  - Source/target languages
  - Chunk size (3000 recommended)
  - Optional glossary
- Monitor translation progress in real-time

### 3. Glossary Tab
- Create custom translation glossaries
- Define how specific terms should be translated
- Load and edit existing glossaries
- Example: "Культиватор" → "Cultivator"

### 4. Library Tab
- View all extracted books
- See translation progress
- Download completed translations as ZIP
- Delete old books and translations

## 🐳 Docker Deployment

### Unraid Installation

**Method 1: Docker Compose (via Compose Manager plugin)**
1. Install "Compose Manager" from Community Applications
2. Create new stack with the provided `docker-compose.yml`
3. Click "Compose Up"

**Method 2: Unraid Template**
1. Go to Docker tab
2. Add Container
3. Configure:
   - **Name**: epub-translator
   - **Repository**: epub-translator:latest
   - **Port**: 5000 → 5000
   - **Path**: /data → /mnt/user/appdata/epub-translator

See [DOCKER_GUIDE.md](DOCKER_GUIDE.md) for detailed instructions.

### Environment Variables

```yaml
environment:
  # Optional: Set API key to avoid entering in UI
  - ANTHROPIC_API_KEY=sk-ant-your-key-here
```

## 🔧 Command Line Usage

### epub_to_chapters.py

```bash
python epub_to_chapters.py <epub_file> [-o OUTPUT_DIR]

Arguments:
  epub_file          Path to the EPUB file
  -o, --output       Output directory (default: chapters)
```

### translate_chapters.py

```bash
python translate_chapters.py <input> -o <output> [options]

Arguments:
  input              Input file or directory
  -o, --output       Output file or directory (required)
  
Options:
  -k, --api-key      Anthropic API key (or set ANTHROPIC_API_KEY)
  -g, --glossary     Path to glossary JSON file
  -s, --source-lang  Source language (default: Russian)
  -t, --target-lang  Target language (default: English)
  -c, --chunk-size   Max characters per chunk (default: 3000, 0 for no chunking)
  -m, --model        Claude model (default: claude-sonnet-4-20250514)
```

## 🛡️ How It Prevents Context Bleed

The Calibre plugin issue was caused by accumulated conversation history. This suite prevents it through:

1. **Fresh Messages**: Every API call creates a completely new message with no conversation history
2. **Explicit Instructions**: Each request explicitly states it's an isolated translation
3. **Safety Checks**: Monitors translation length ratios to detect anomalies (>3x = warning)
4. **Smart Chunking**: Keeps requests small and manageable
5. **Clear System Prompts**: Tells Claude explicitly not to assume prior context

### What Happened with Calibre
```
Request 1: Translate "Глава 1" → "Chapter 1"
Request 2: (with history) Translate "next paragraph"
Request 3: (with growing history) Claude remembers everything
Request 4: Asked for single word → Returns entire chapter!
```

### How This Suite Works
```
Request 1: Translate "Глава 1" → "Chapter 1" ✓
Request 2: (NEW, no history) Translate "paragraph 1" → translation ✓
Request 3: (NEW, no history) Translate "paragraph 2" → translation ✓
Every request is isolated!
```

## 💰 Cost Management

With ~3000 character chunks, a typical novel chapter (15,000 chars):
- **Input tokens**: ~1,200 per chunk × 5 chunks = ~6,000 tokens
- **Output tokens**: Similar or slightly more depending on language expansion

Using Claude Sonnet 4 (as of 2025):
- Input: $3 per million tokens
- Output: $15 per million tokens

**For a 300,000 character novel:**
- Estimated cost: **$2-4** depending on translation expansion
- ~60,000 input tokens + ~60,000 output tokens

**Tips to reduce costs:**
- Use larger chunk sizes (5000-8000) for fewer API calls
- Test with one chapter first
- Monitor your Anthropic dashboard

## 📚 Example Workflow

### Web Interface (Easiest)
1. Upload EPUB → Extract chapters
2. Create/select glossary
3. Click translate → Monitor progress
4. Download ZIP when complete

### Command Line
```bash
# Extract chapters
python epub_to_chapters.py "Russian_LitRPG_Novel.epub" -o chapters

# Create glossary
cat > my_glossary.json << EOF
{
  "Культиватор": "Cultivator",
  "Ци": "Qi",
  "Дао": "Dao"
}
EOF

# Test with one chapter
python translate_chapters.py chapters/Russian_LitRPG_Novel_chapter_001.txt \
  -o test.txt -g my_glossary.json

# Translate all chapters
python translate_chapters.py chapters/ -o translated/ \
  -g my_glossary.json -c 4000
```

## 🔍 Troubleshooting

### Web Interface Issues
- **Can't access UI**: Check if Docker container is running: `docker ps`
- **Upload fails**: Check file size limit (100MB max by default)
- **Translation stalls**: Check API key and Anthropic dashboard for limits

### Translation Issues
- **"Translation suspiciously long" warning**: Possible context bleed detected, but file is saved. Review manually.
- **Rate limit errors**: Wait a few minutes and resume (already-completed files are skipped)
- **API key errors**: Verify key is correct in UI or environment variable

### Docker Issues
- **Port already in use**: Change port in docker-compose.yml: `"8080:5000"`
- **Permission errors**: Check volume permissions
- **Container won't start**: View logs: `docker-compose logs`

## 📁 File Structure

```
epub-translation-suite/
├── app.py                 # Flask web application
├── epub_to_chapters.py    # EPUB extraction script
├── translate_chapters.py  # Translation script
├── requirements.txt       # Python dependencies
├── Dockerfile            # Docker image definition
├── docker-compose.yml    # Docker Compose configuration
├── start.sh             # Helper script for Docker
├── templates/
│   └── index.html       # Web UI
├── README.md            # This file
└── DOCKER_GUIDE.md      # Detailed Docker documentation
```

## 🔐 Security Notes

1. **API Key**: Never commit your API key. Use environment variables or enter in UI
2. **Access Control**: No built-in authentication - use reverse proxy if exposing to internet
3. **Data Storage**: All data stored in `/data` volume - configure backups appropriately

## 📊 System Requirements

- **Docker**: Version 20.10 or higher
- **Python** (if running locally): 3.13+
- **RAM**: 512MB - 1GB
- **CPU**: 1-2 cores
- **Disk**: Varies by book sizes (1-2GB per large book typical)

## 🎯 Use Cases

Perfect for:
- Translating Russian LitRPG novels
- Chinese webnovels (with your abridgement needs in mind)
- Any foreign language EPUB books
- Maintaining consistent terminology across long works
- Batch translation projects

## 📝 License

MIT

## 🙏 Credits

Built for translating literature with Claude AI, addressing context bleed issues in existing translation tools.
#!/usr/bin/env python3
"""
EPUB Translation Suite - Web Interface
Flask application for extracting and translating EPUB files.
"""

from flask import Flask, render_template, request, jsonify, send_file, redirect, url_for
from werkzeug.utils import secure_filename
import os
import json
import threading
from pathlib import Path
from datetime import datetime
import zipfile
import shutil

from epub_to_chapters import extract_chapters
from translate_chapters import ChapterTranslator

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024  # 100MB max file size
app.config['UPLOAD_FOLDER'] = '/data/uploads'
app.config['CHAPTERS_FOLDER'] = '/data/chapters'
app.config['TRANSLATIONS_FOLDER'] = '/data/translations'
app.config['GLOSSARIES_FOLDER'] = '/data/glossaries'

# Ensure directories exist
for folder in [app.config['UPLOAD_FOLDER'], app.config['CHAPTERS_FOLDER'],
               app.config['TRANSLATIONS_FOLDER'], app.config['GLOSSARIES_FOLDER']]:
    os.makedirs(folder, exist_ok=True)

# Global state for tracking jobs
jobs = {}
job_lock = threading.Lock()


def get_job_status(job_id):
    """Get current status of a job."""
    with job_lock:
        return jobs.get(job_id, {})


def update_job_status(job_id, status_update):
    """Update job status."""
    with job_lock:
        if job_id not in jobs:
            jobs[job_id] = {
                'created': datetime.now().isoformat(),
                'status': 'pending',
                'progress': 0,
                'message': '',
                'error': None
            }
        jobs[job_id].update(status_update)


@app.route('/')
def index():
    """Main page."""
    return render_template('index.html')


@app.route('/api/upload-epub', methods=['POST'])
def upload_epub():
    """Upload and extract EPUB file."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file provided'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not file.filename.endswith('.epub'):
        return jsonify({'error': 'File must be an EPUB'}), 400

    # Save uploaded file
    filename = secure_filename(file.filename)
    book_id = Path(filename).stem
    upload_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(upload_path)

    # Create output directory for chapters
    chapters_dir = os.path.join(app.config['CHAPTERS_FOLDER'], book_id)

    try:
        # Extract chapters
        extract_chapters(upload_path, chapters_dir)

        # Count extracted chapters
        chapter_files = list(Path(chapters_dir).glob('*.txt'))

        return jsonify({
            'success': True,
            'book_id': book_id,
            'chapters': len(chapter_files),
            'message': f'Extracted {len(chapter_files)} chapters'
        })

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/books')
def list_books():
    """List all extracted books."""
    books = []
    chapters_dir = Path(app.config['CHAPTERS_FOLDER'])

    if chapters_dir.exists():
        for book_dir in chapters_dir.iterdir():
            if book_dir.is_dir():
                chapter_files = list(book_dir.glob('*.txt'))

                # Check if translation exists
                trans_dir = Path(app.config['TRANSLATIONS_FOLDER']) / book_dir.name
                trans_files = list(trans_dir.glob('*.txt')) if trans_dir.exists() else []

                books.append({
                    'id': book_dir.name,
                    'chapters': len(chapter_files),
                    'translated': len(trans_files),
                    'complete': len(trans_files) == len(chapter_files) and len(chapter_files) > 0
                })

    return jsonify({'books': books})


@app.route('/api/glossaries')
def list_glossaries():
    """List all saved glossaries."""
    glossaries = []
    glossary_dir = Path(app.config['GLOSSARIES_FOLDER'])

    if glossary_dir.exists():
        for glossary_file in glossary_dir.glob('*.json'):
            try:
                with open(glossary_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                glossaries.append({
                    'name': glossary_file.stem,
                    'entries': len(data)
                })
            except:
                pass

    return jsonify({'glossaries': glossaries})


@app.route('/api/glossary/<name>')
def get_glossary(name):
    """Get glossary contents."""
    glossary_path = os.path.join(app.config['GLOSSARIES_FOLDER'], f"{name}.json")

    if not os.path.exists(glossary_path):
        return jsonify({'error': 'Glossary not found'}), 404

    with open(glossary_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    return jsonify({'glossary': data})


@app.route('/api/glossary', methods=['POST'])
def save_glossary():
    """Save a glossary."""
    data = request.json
    name = data.get('name', '').strip()
    glossary = data.get('glossary', {})

    if not name:
        return jsonify({'error': 'Glossary name required'}), 400

    # Sanitize name
    name = secure_filename(name)
    glossary_path = os.path.join(app.config['GLOSSARIES_FOLDER'], f"{name}.json")

    with open(glossary_path, 'w', encoding='utf-8') as f:
        json.dump(glossary, f, ensure_ascii=False, indent=2)

    return jsonify({'success': True, 'message': f'Glossary "{name}" saved'})


@app.route('/api/translate', methods=['POST'])
def start_translation():
    """Start translation job."""
    data = request.json

    book_id = data.get('book_id')
    api_key = data.get('api_key')
    source_lang = data.get('source_lang', 'Russian')
    target_lang = data.get('target_lang', 'English')
    chunk_size = int(data.get('chunk_size', 3000))
    glossary_name = data.get('glossary')
    model = data.get('model', 'claude-sonnet-4-20250514')

    if not book_id or not api_key:
        return jsonify({'error': 'book_id and api_key required'}), 400

    # Create job ID
    job_id = f"{book_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"

    # Start translation in background thread
    thread = threading.Thread(
        target=translate_book_job,
        args=(job_id, book_id, api_key, source_lang, target_lang,
              chunk_size, glossary_name, model)
    )
    thread.daemon = True
    thread.start()

    return jsonify({
        'success': True,
        'job_id': job_id,
        'message': 'Translation started'
    })


def translate_book_job(job_id, book_id, api_key, source_lang, target_lang,
                       chunk_size, glossary_name, model):
    """Background job for translating a book."""
    try:
        update_job_status(job_id, {
            'status': 'running',
            'message': 'Initializing translator...'
        })

        # Initialize translator
        translator = ChapterTranslator(api_key, model=model)

        # Load glossary if specified
        if glossary_name:
            glossary_path = os.path.join(
                app.config['GLOSSARIES_FOLDER'],
                f"{glossary_name}.json"
            )
            if os.path.exists(glossary_path):
                translator.load_glossary(glossary_path)
                update_job_status(job_id, {
                    'message': f'Loaded glossary: {glossary_name}'
                })

        # Get input/output directories
        input_dir = os.path.join(app.config['CHAPTERS_FOLDER'], book_id)
        output_dir = os.path.join(app.config['TRANSLATIONS_FOLDER'], book_id)
        os.makedirs(output_dir, exist_ok=True)

        # Get list of files
        files = sorted(Path(input_dir).glob('*.txt'))
        total_files = len(files)

        update_job_status(job_id, {
            'total_files': total_files,
            'message': f'Found {total_files} chapters to translate'
        })

        # Translate each file
        for i, input_file in enumerate(files, 1):
            output_file = Path(output_dir) / input_file.name

            # Skip if already exists
            if output_file.exists():
                update_job_status(job_id, {
                    'progress': int((i / total_files) * 100),
                    'current_file': input_file.name,
                    'message': f'Skipping {input_file.name} (already exists)'
                })
                continue

            update_job_status(job_id, {
                'progress': int((i / total_files) * 100),
                'current_file': input_file.name,
                'message': f'Translating {input_file.name} ({i}/{total_files})'
            })

            # Translate
            translator.translate_file(
                input_file,
                output_file,
                source_lang=source_lang,
                target_lang=target_lang,
                chunk_size=chunk_size
            )

        update_job_status(job_id, {
            'status': 'complete',
            'progress': 100,
            'message': 'Translation complete!'
        })

    except Exception as e:
        update_job_status(job_id, {
            'status': 'error',
            'error': str(e),
            'message': f'Error: {str(e)}'
        })


@app.route('/api/job/<job_id>')
def get_job(job_id):
    """Get job status."""
    status = get_job_status(job_id)
    if not status:
        return jsonify({'error': 'Job not found'}), 404
    return jsonify(status)


@app.route('/api/download/<book_id>')
def download_translation(book_id):
    """Download translated book as ZIP."""
    trans_dir = os.path.join(app.config['TRANSLATIONS_FOLDER'], book_id)

    if not os.path.exists(trans_dir):
        return jsonify({'error': 'Translation not found'}), 404

    # Create ZIP file
    zip_path = f"/tmp/{book_id}_translated.zip"
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
        for file in Path(trans_dir).glob('*.txt'):
            zipf.write(file, file.name)

    return send_file(
        zip_path,
        mimetype='application/zip',
        as_attachment=True,
        download_name=f"{book_id}_translated.zip"
    )


@app.route('/api/delete/<book_id>', methods=['DELETE'])
def delete_book(book_id):
    """Delete a book and its translations."""
    chapters_dir = os.path.join(app.config['CHAPTERS_FOLDER'], book_id)
    trans_dir = os.path.join(app.config['TRANSLATIONS_FOLDER'], book_id)

    if os.path.exists(chapters_dir):
        shutil.rmtree(chapters_dir)

    if os.path.exists(trans_dir):
        shutil.rmtree(trans_dir)

    return jsonify({'success': True, 'message': 'Book deleted'})


if __name__ == '__main__':
    # Get API key from environment (optional - can be provided via UI)
    api_key = os.environ.get('ANTHROPIC_API_KEY')
    if api_key:
        print(f"API key loaded from environment")
    else:
        print("No API key in environment - will need to provide via UI")

    app.run(host='0.0.0.0', port=5000, debug=False)
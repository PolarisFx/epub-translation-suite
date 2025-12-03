#!/usr/bin/env python3
"""
EPUB Chapter Extractor
Extracts chapters from EPUB files into separate text files for API processing.
"""

import zipfile
import os
import re
from pathlib import Path
from html.parser import HTMLParser
from xml.etree import ElementTree as ET


class HTMLToText(HTMLParser):
    """Convert HTML to plain text, preserving paragraph structure."""

    def __init__(self):
        super().__init__()
        self.text = []
        self.skip = False

    def handle_starttag(self, tag, attrs):
        # Skip script and style content
        if tag in ('script', 'style'):
            self.skip = True
        # Add newlines for block elements
        elif tag in ('p', 'div', 'br', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6'):
            self.text.append('\n')

    def handle_endtag(self, tag):
        if tag in ('script', 'style'):
            self.skip = False
        elif tag in ('p', 'div'):
            self.text.append('\n')

    def handle_data(self, data):
        if not self.skip:
            self.text.append(data)

    def get_text(self):
        # Clean up excessive whitespace
        text = ''.join(self.text)
        text = re.sub(r'\n\s*\n\s*\n+', '\n\n', text)  # Max 2 newlines
        return text.strip()


def extract_text_from_html(html_content):
    """Extract plain text from HTML content."""
    parser = HTMLToText()
    parser.feed(html_content)
    return parser.get_text()


def get_epub_spine(epub_path):
    """
    Extract the reading order (spine) from the EPUB.
    Returns list of content file paths in reading order.
    """
    with zipfile.ZipFile(epub_path, 'r') as zf:
        # Find the OPF file (package document)
        container_data = zf.read('META-INF/container.xml')
        container_root = ET.fromstring(container_data)

        # Namespace handling
        ns = {'cont': 'urn:oasis:names:tc:opendocument:xmlns:container'}
        opf_path = container_root.find('.//cont:rootfile', ns).get('full-path')

        # Parse OPF file
        opf_data = zf.read(opf_path)
        opf_root = ET.fromstring(opf_data)

        # Get namespace
        opf_ns = {'opf': 'http://www.idpf.org/2007/opf'}
        if not opf_root.tag.startswith('{'):
            opf_ns = {}  # No namespace

        # Build manifest (id -> href mapping)
        manifest = {}
        for item in opf_root.findall('.//{http://www.idpf.org/2007/opf}item'):
            manifest[item.get('id')] = item.get('href')

        # If no namespace worked, try without
        if not manifest:
            for item in opf_root.findall('.//item'):
                manifest[item.get('id')] = item.get('href')

        # Get spine (reading order)
        spine_items = []
        for itemref in opf_root.findall('.//{http://www.idpf.org/2007/opf}itemref'):
            idref = itemref.get('idref')
            if idref in manifest:
                spine_items.append(manifest[idref])

        # If no namespace worked, try without
        if not spine_items:
            for itemref in opf_root.findall('.//itemref'):
                idref = itemref.get('idref')
                if idref in manifest:
                    spine_items.append(manifest[idref])

        # Resolve paths relative to OPF location
        opf_dir = os.path.dirname(opf_path)
        spine_items = [os.path.join(opf_dir, item) for item in spine_items]

        return spine_items


def extract_chapters(epub_path, output_dir):
    """
    Extract chapters from EPUB file into separate text files.

    Args:
        epub_path: Path to the EPUB file
        output_dir: Directory to save chapter text files
    """
    epub_path = Path(epub_path)
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Get the spine (reading order)
    spine = get_epub_spine(epub_path)

    print(f"Found {len(spine)} content files in reading order")

    # Extract each chapter
    with zipfile.ZipFile(epub_path, 'r') as zf:
        for idx, content_path in enumerate(spine, 1):
            try:
                # Read HTML content
                html_content = zf.read(content_path).decode('utf-8', errors='ignore')

                # Convert to text
                text = extract_text_from_html(html_content)

                # Skip if too short (likely front matter or empty)
                if len(text.strip()) < 100:
                    print(f"  Skipping {content_path} (too short)")
                    continue

                # Create output filename
                base_name = epub_path.stem
                output_file = output_dir / f"{base_name}_chapter_{idx:03d}.txt"

                # Save to file
                with open(output_file, 'w', encoding='utf-8') as f:
                    f.write(text)

                print(f"  Extracted: {output_file.name} ({len(text):,} chars)")

            except Exception as e:
                print(f"  Error processing {content_path}: {e}")

    print(f"\nExtraction complete! Files saved to: {output_dir}")


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description='Extract chapters from EPUB files into text files for API processing'
    )
    parser.add_argument('epub_file', help='Path to the EPUB file')
    parser.add_argument(
        '-o', '--output',
        default='chapters',
        help='Output directory for chapter files (default: chapters)'
    )

    args = parser.parse_args()

    if not os.path.exists(args.epub_file):
        print(f"Error: File not found: {args.epub_file}")
        return 1

    extract_chapters(args.epub_file, args.output)
    return 0


if __name__ == '__main__':
    exit(main())
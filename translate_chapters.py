#!/usr/bin/env python3
"""
Chapter Translator
Translates text files using Claude API with glossary support and context isolation.
"""

import os
import json
import time
from pathlib import Path
from anthropic import Anthropic


class ChapterTranslator:
    """Translates text chapters using Claude API with strict context isolation."""

    def __init__(self, api_key, model="claude-sonnet-4-20250514"):
        self.client = Anthropic(api_key=api_key)
        self.model = model
        self.glossary = {}

    def load_glossary(self, glossary_path):
        """
        Load translation glossary from JSON file.
        Format: {"original_term": "translated_term", ...}
        """
        if os.path.exists(glossary_path):
            with open(glossary_path, 'r', encoding='utf-8') as f:
                self.glossary = json.load(f)
            print(f"Loaded {len(self.glossary)} glossary entries")
        else:
            print(f"Warning: Glossary file not found: {glossary_path}")

    def create_glossary_text(self):
        """Format glossary for inclusion in prompt."""
        if not self.glossary:
            return ""

        glossary_lines = [f"- {orig} → {trans}" for orig, trans in self.glossary.items()]
        return "\n".join(glossary_lines)

    def translate_chunk(self, text, source_lang, target_lang, chunk_num=None):
        """
        Translate a single chunk of text with complete context isolation.
        Each call is completely independent - no conversation history.
        """
        glossary_text = self.create_glossary_text()
        glossary_section = ""
        if glossary_text:
            glossary_section = f"""

GLOSSARY - Use these exact translations for the following terms:
{glossary_text}
"""

        chunk_info = f" (chunk {chunk_num})" if chunk_num else ""

        system_prompt = f"""You are a professional translator specializing in literary translation from {source_lang} to {target_lang}.

Your task is to translate ONLY the text provided in the user message. Do not add commentary, explanations, or anything beyond the translation itself.

Key requirements:
1. Translate the EXACT text provided - nothing more, nothing less
2. Preserve paragraph breaks and formatting
3. Maintain the narrative voice and style
4. Use natural, fluent {target_lang}
5. Do NOT add any preamble like "Here is the translation:" or postamble
6. Do NOT explain your translation choices
7. Output ONLY the translated text{glossary_section}

Remember: This is a single isolated translation request. You have no context from previous translations. Translate only what is provided."""

        user_prompt = f"""Translate this {source_lang} text to {target_lang}{chunk_info}:

{text}"""

        try:
            # Create a completely fresh message - no conversation history
            message = self.client.messages.create(
                model=self.model,
                max_tokens=8000,
                system=system_prompt,
                messages=[
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ]
            )

            translation = message.content[0].text

            # Safety check: if translation is suspiciously longer than source, flag it
            ratio = len(translation) / len(text) if len(text) > 0 else 0
            if ratio > 3.0:  # Translation is 3x longer than source
                print(f"    WARNING: Translation suspiciously long (ratio: {ratio:.2f})")
                print(f"    Source length: {len(text)}, Translation length: {len(translation)}")

            return translation

        except Exception as e:
            print(f"    Error during translation: {e}")
            raise

    def translate_file(self, input_file, output_file, source_lang="Russian",
                       target_lang="English", chunk_size=3000):
        """
        Translate a single file, optionally splitting into chunks.

        Args:
            input_file: Path to input text file
            output_file: Path to output translated file
            source_lang: Source language name
            target_lang: Target language name
            chunk_size: Maximum characters per chunk (0 for no chunking)
        """
        print(f"\nTranslating: {input_file}")

        # Read source text
        with open(input_file, 'r', encoding='utf-8') as f:
            source_text = f.read()

        print(f"  Source length: {len(source_text):,} characters")

        # If text is small enough, translate in one go
        if chunk_size == 0 or len(source_text) <= chunk_size:
            print(f"  Translating in single request...")
            translation = self.translate_chunk(source_text, source_lang, target_lang)

            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(translation)

            print(f"  ✓ Complete: {output_file}")
            return

        # Otherwise, split into chunks by paragraph
        print(f"  Splitting into chunks (~{chunk_size} chars each)...")
        paragraphs = source_text.split('\n\n')

        chunks = []
        current_chunk = []
        current_size = 0

        for para in paragraphs:
            para_size = len(para) + 2  # +2 for the \n\n we'll add back

            if current_size + para_size > chunk_size and current_chunk:
                # Save current chunk and start new one
                chunks.append('\n\n'.join(current_chunk))
                current_chunk = [para]
                current_size = para_size
            else:
                current_chunk.append(para)
                current_size += para_size

        # Don't forget the last chunk
        if current_chunk:
            chunks.append('\n\n'.join(current_chunk))

        print(f"  Created {len(chunks)} chunks")

        # Translate each chunk independently
        translations = []
        for i, chunk in enumerate(chunks, 1):
            print(f"  Translating chunk {i}/{len(chunks)} ({len(chunk):,} chars)...")
            translation = self.translate_chunk(chunk, source_lang, target_lang, i)
            translations.append(translation)

            # Small delay to avoid rate limits
            if i < len(chunks):
                time.sleep(0.5)

        # Combine translations
        final_translation = '\n\n'.join(translations)

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(final_translation)

        print(f"  ✓ Complete: {output_file}")

    def translate_directory(self, input_dir, output_dir, source_lang="Russian",
                            target_lang="English", chunk_size=3000, pattern="*.txt"):
        """
        Translate all files matching pattern in input_dir.

        Args:
            input_dir: Directory containing source files
            output_dir: Directory for translated files
            source_lang: Source language name
            target_lang: Target language name
            chunk_size: Maximum characters per chunk (0 for no chunking)
            pattern: File pattern to match (default: *.txt)
        """
        input_dir = Path(input_dir)
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        files = sorted(input_dir.glob(pattern))

        if not files:
            print(f"No files matching '{pattern}' found in {input_dir}")
            return

        print(f"Found {len(files)} files to translate")
        print(f"Source: {source_lang} → Target: {target_lang}")
        print(f"Chunk size: {chunk_size if chunk_size > 0 else 'No chunking'}")

        for i, input_file in enumerate(files, 1):
            output_file = output_dir / input_file.name

            # Skip if already translated
            if output_file.exists():
                print(f"\n[{i}/{len(files)}] Skipping {input_file.name} (already exists)")
                continue

            print(f"\n[{i}/{len(files)}] Processing {input_file.name}")

            try:
                self.translate_file(
                    input_file,
                    output_file,
                    source_lang=source_lang,
                    target_lang=target_lang,
                    chunk_size=chunk_size
                )
            except Exception as e:
                print(f"  ✗ Failed: {e}")
                # Continue with next file rather than crashing
                continue

        print(f"\n{'=' * 60}")
        print(f"Translation complete!")
        print(f"Output directory: {output_dir}")


def main():
    import argparse

    parser = argparse.ArgumentParser(
        description='Translate text files using Claude API with glossary support'
    )
    parser.add_argument(
        'input',
        help='Input file or directory'
    )
    parser.add_argument(
        '-o', '--output',
        required=True,
        help='Output file or directory'
    )
    parser.add_argument(
        '-k', '--api-key',
        default=os.environ.get('ANTHROPIC_API_KEY'),
        help='Anthropic API key (or set ANTHROPIC_API_KEY env var)'
    )
    parser.add_argument(
        '-g', '--glossary',
        help='Path to glossary JSON file'
    )
    parser.add_argument(
        '-s', '--source-lang',
        default='Russian',
        help='Source language (default: Russian)'
    )
    parser.add_argument(
        '-t', '--target-lang',
        default='English',
        help='Target language (default: English)'
    )
    parser.add_argument(
        '-c', '--chunk-size',
        type=int,
        default=3000,
        help='Maximum characters per chunk (0 for no chunking, default: 3000)'
    )
    parser.add_argument(
        '-m', '--model',
        default='claude-sonnet-4-20250514',
        help='Claude model to use (default: claude-sonnet-4-20250514)'
    )

    args = parser.parse_args()

    if not args.api_key:
        print("Error: API key required. Set ANTHROPIC_API_KEY env var or use --api-key")
        return 1

    # Create translator
    translator = ChapterTranslator(args.api_key, model=args.model)

    # Load glossary if provided
    if args.glossary:
        translator.load_glossary(args.glossary)

    # Check if input is file or directory
    input_path = Path(args.input)

    if input_path.is_file():
        # Single file translation
        translator.translate_file(
            input_path,
            args.output,
            source_lang=args.source_lang,
            target_lang=args.target_lang,
            chunk_size=args.chunk_size
        )
    elif input_path.is_dir():
        # Directory translation
        translator.translate_directory(
            input_path,
            args.output,
            source_lang=args.source_lang,
            target_lang=args.target_lang,
            chunk_size=args.chunk_size
        )
    else:
        print(f"Error: {input_path} is not a file or directory")
        return 1

    return 0


if __name__ == '__main__':
    exit(main())
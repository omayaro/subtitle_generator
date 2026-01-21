#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SRT file translator script
Translates English subtitles to Korean using free translation service.
"""

import sys
import re
import time

try:
    from deep_translator import GoogleTranslator
except ImportError:
    print("Error: deep-translator library is not installed.")
    print("Please install it using: pip install deep-translator")
    sys.exit(1)

def parse_time(time_str):
    """Convert SRT timestamp to seconds"""
    time_parts = time_str.split(':')
    hours = int(time_parts[0])
    minutes = int(time_parts[1])
    seconds_parts = time_parts[2].split(',')
    seconds = int(seconds_parts[0])
    milliseconds = int(seconds_parts[1])
    total_seconds = hours * 3600 + minutes * 60 + seconds + milliseconds / 1000.0
    return total_seconds

def parse_srt(filename):
    """Parse SRT file and return subtitle list"""
    with open(filename, 'r', encoding='utf-8') as f:
        content = f.read()
    
    # Split SRT entries (separated by blank lines)
    blocks = re.split(r'\n\s*\n', content.strip())
    
    subtitles = []
    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) < 3:
            continue
        
        # Extract index, timestamp, text
        index = int(lines[0])
        time_line = lines[1]
        text = '\n'.join(lines[2:])
        
        # Parse timestamp
        time_match = re.match(r'(\d{2}:\d{2}:\d{2},\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2},\d{3})', time_line)
        if not time_match:
            continue
        
        subtitles.append({
            'index': index,
            'start_str': time_match.group(1),
            'end_str': time_match.group(2),
            'text': text.strip()
        })
    
    return subtitles

def detect_language(text):
    """Detect if text contains Korean characters"""
    korean_pattern = re.compile(r'[가-힣]')
    return bool(korean_pattern.search(text))

def translate_srt_file(input_file, output_file):
    """Translate SRT file (auto-detects source language: Korean <-> English)"""
    import os
    
    # Check if input file exists
    if not os.path.exists(input_file):
        print(f"Error: Input subtitle file not found: {input_file}")
        sys.exit(1)
    
    print(f"Reading subtitle file: {input_file}")
    subtitles = parse_srt(input_file)
    
    if not subtitles:
        print(f"Error: No subtitles found in file: {input_file}")
        sys.exit(1)
    
    # Detect source language by checking first few subtitle entries
    sample_text = ' '.join([sub['text'] for sub in subtitles[:5]])
    is_korean = detect_language(sample_text)
    
    if is_korean:
        source_lang = 'ko'
        target_lang = 'en'
        print(f"Found {len(subtitles)} subtitle entries")
        print("Detected Korean subtitles. Translating to English...")
    else:
        source_lang = 'en'
        target_lang = 'ko'
        print(f"Found {len(subtitles)} subtitle entries")
        print("Detected English subtitles. Translating to Korean...")
    
    translator = GoogleTranslator(source=source_lang, target=target_lang)
    translated_subs = []
    
    for i, sub in enumerate(subtitles, 1):
        try:
            # Translate text
            translated_text = translator.translate(sub['text'])
            
            translated_subs.append({
                'index': sub['index'],
                'start_str': sub['start_str'],
                'end_str': sub['end_str'],
                'text': translated_text
            })
            
            # Progress indicator
            if i % 10 == 0:
                print(f"  Translated {i}/{len(subtitles)} entries...")
            
            # Small delay to avoid rate limiting
            time.sleep(0.1)
            
        except Exception as e:
            print(f"Warning: Failed to translate entry {i}: {e}")
            # Use original text if translation fails
            translated_subs.append({
                'index': sub['index'],
                'start_str': sub['start_str'],
                'end_str': sub['end_str'],
                'text': sub['text']
            })
    
    # Save translated file
    print(f"Saving translated file: {output_file}")
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            for sub in translated_subs:
                f.write(f"{sub['index']}\n")
                f.write(f"{sub['start_str']} --> {sub['end_str']}\n")
                f.write(f"{sub['text']}\n\n")
        
        print(f"Translation completed! Translated {len(translated_subs)} entries")
    except Exception as e:
        print(f"Error: Failed to save translated file: {e}")
        sys.exit(1)

if __name__ == '__main__':
    if len(sys.argv) != 3:
        print("Usage: translate_srt.py <input_srt> <output_srt>")
        print("Example: translate_srt.py video.en.srt video.ko.srt")
        print("Example: translate_srt.py video.ko.srt video.en.srt")
        print("Note: Language is auto-detected (Korean <-> English)")
        sys.exit(1)
    
    input_file = sys.argv[1]
    output_file = sys.argv[2]
    
    translate_srt_file(input_file, output_file)

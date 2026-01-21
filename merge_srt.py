#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SRT file merger script
Merges Korean and English subtitles by time range into a single SRT file.
Korean subtitles appear on top, English subtitles appear below.
"""

import sys
import re
from datetime import timedelta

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
        
        start_time = parse_time(time_match.group(1))
        end_time = parse_time(time_match.group(2))
        
        subtitles.append({
            'index': index,
            'start': start_time,
            'end': end_time,
            'start_str': time_match.group(1),
            'end_str': time_match.group(2),
            'text': text.strip()
        })
    
    return subtitles

def find_closest_subtitle(target_time, subtitles, threshold=2.0, exclude_indices=None):
    """Find the closest subtitle to the given time (within threshold seconds)"""
    if exclude_indices is None:
        exclude_indices = set()
    
    closest = None
    closest_index = None
    min_diff = float('inf')
    
    for idx, sub in enumerate(subtitles):
        if idx in exclude_indices:
            continue
        
        # Calculate middle time of subtitle
        mid_time = (sub['start'] + sub['end']) / 2
        diff = abs(target_time - mid_time)
        
        if diff < min_diff and diff <= threshold:
            min_diff = diff
            closest = sub
            closest_index = idx
    
    return closest, closest_index

def merge_srt_files(ko_file, en_file, output_file):
    """Merge Korean and English SRT files"""
    import os
    
    # Check if files exist
    if not os.path.exists(ko_file):
        print(f"Error: Korean subtitle file not found: {ko_file}")
        sys.exit(1)
    
    if not os.path.exists(en_file):
        print(f"Error: English subtitle file not found: {en_file}")
        sys.exit(1)
    
    ko_subs = parse_srt(ko_file)
    en_subs = parse_srt(en_file)
    
    if not ko_subs:
        print(f"Error: No subtitles found in Korean file: {ko_file}")
        sys.exit(1)
    
    if not en_subs:
        print(f"Error: No subtitles found in English file: {en_file}")
        sys.exit(1)
    
    merged = []
    index = 1
    
    # Track which English subtitles have been matched
    matched_en_indices = set()
    
    # Merge based on Korean subtitles
    for ko_sub in ko_subs:
        ko_mid = (ko_sub['start'] + ko_sub['end']) / 2
        
        # Find closest English subtitle (excluding already matched ones)
        en_sub, en_index = find_closest_subtitle(ko_mid, en_subs, exclude_indices=matched_en_indices)
        
        if en_sub and en_index is not None:
            # Mark this English subtitle as matched
            matched_en_indices.add(en_index)
            
            # Use wider time range from both subtitles
            start_time = min(ko_sub['start'], en_sub['start'])
            end_time = max(ko_sub['end'], en_sub['end'])
            
            # Convert time to SRT format
            start_str = ko_sub['start_str'] if ko_sub['start'] <= en_sub['start'] else en_sub['start_str']
            end_str = ko_sub['end_str'] if ko_sub['end'] >= en_sub['end'] else en_sub['end_str']
            
            merged_text = f"{ko_sub['text']}\n{en_sub['text']}"
        else:
            # Korean only if no English subtitle found
            start_str = ko_sub['start_str']
            end_str = ko_sub['end_str']
            merged_text = ko_sub['text']
        
        merged.append({
            'index': index,
            'start_str': start_str,
            'end_str': end_str,
            'text': merged_text
        })
        index += 1
    
    # Add remaining English subtitles (not matched with Korean)
    for i, en_sub in enumerate(en_subs):
        if i not in matched_en_indices:
            # English only if no Korean subtitle found
            merged.append({
                'index': index,
                'start_str': en_sub['start_str'],
                'end_str': en_sub['end_str'],
                'text': en_sub['text']
            })
            index += 1
    
    # Sort by time
    merged.sort(key=lambda x: parse_time(x['start_str']))
    
    # Reindex
    for i, sub in enumerate(merged, 1):
        sub['index'] = i
    
    # Save to file
    try:
        with open(output_file, 'w', encoding='utf-8') as f:
            for sub in merged:
                f.write(f"{sub['index']}\n")
                f.write(f"{sub['start_str']} --> {sub['end_str']}\n")
                f.write(f"{sub['text']}\n\n")
        
        print(f"Merged {len(merged)} subtitle entries")
    except Exception as e:
        print(f"Error: Failed to save merged file: {e}")
        sys.exit(1)

if __name__ == '__main__':
    if len(sys.argv) != 4:
        print("Usage: merge_srt.py <korean_srt> <english_srt> <output_srt>")
        sys.exit(1)
    
    ko_file = sys.argv[1]
    en_file = sys.argv[2]
    output_file = sys.argv[3]
    
    merge_srt_files(ko_file, en_file, output_file)

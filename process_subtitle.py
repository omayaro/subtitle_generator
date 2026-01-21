#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Main subtitle processing script
Handles Unicode file paths properly
"""
import sys
import os
import subprocess

def get_basename(filepath):
    """Extract basename from file path"""
    return os.path.splitext(os.path.basename(filepath))[0]

def get_python_cmd():
    """Get Python command (py -> python -> python3)"""
    import shutil
    # Try py launcher first (recommended for Windows)
    if shutil.which('py'):
        return 'py'
    elif shutil.which('python'):
        return 'python'
    elif shutil.which('python3'):
        return 'python3'
    else:
        return 'python'  # Default fallback

def run_command(cmd, check=True):
    """Run command and return exit code"""
    try:
        # Use shell=True for Windows compatibility
        result = subprocess.run(cmd, shell=True, check=check, encoding='utf-8', errors='ignore')
        return result.returncode
    except subprocess.CalledProcessError as e:
        return e.returncode
    except Exception as e:
        print(f"Warning: Command execution error: {e}")
        return 1

def main():
    if len(sys.argv) < 2:
        print("Usage: process_subtitle.py <input_file> [language/action]")
        print("Language: en (default), ko, both")
        print("Action: translate (for SRT), merge (for two SRT files)")
        sys.exit(1)
    
    # Check if this is a merge operation (three arguments: file1, file2, "merge")
    if len(sys.argv) >= 4 and sys.argv[3].lower() == "merge":
        # Merge two SRT files
        ko_file = os.path.normpath(sys.argv[1])
        en_file = os.path.normpath(sys.argv[2])
        
        if not os.path.exists(ko_file):
            print(f"Error: Korean SRT file not found: {ko_file}")
            sys.exit(1)
        if not os.path.exists(en_file):
            print(f"Error: English SRT file not found: {en_file}")
            sys.exit(1)
        
        # Output file: use directory of first file, basename from first file
        input_dir = os.path.dirname(os.path.abspath(ko_file))
        basename = get_basename(ko_file)
        # Remove .ko extension if present to get base name
        if basename.endswith('.ko'):
            basename = basename[:-3]
        output_srt = os.path.join(input_dir, f"{basename}.merged.srt")
        
        print(f"\n=== Combining subtitles (Korean + English)... ===")
        abs_ko = os.path.abspath(ko_file)
        abs_en = os.path.abspath(en_file)
        abs_output = os.path.abspath(output_srt)
        python_cmd = get_python_cmd()
        merge_cmd = f'{python_cmd} merge_srt.py "{abs_ko}" "{abs_en}" "{abs_output}"'
        if run_command(merge_cmd) != 0:
            print("\nERROR: Merge failed.")
            sys.exit(1)
        
        print(f"\n=== Done! Generated file: ===")
        print(f"{output_srt}")
        print("\nProcess completed.")
        return
    
    # Handle Unicode file paths properly
    input_file = sys.argv[1]
    lang_option = sys.argv[2] if len(sys.argv) > 2 else "en"
    
    # Normalize path
    input_file = os.path.normpath(input_file)
    
    if not os.path.exists(input_file):
        print(f"Error: Input file not found: {input_file}")
        print(f"Received path (repr): {repr(sys.argv[1])}")
        print(f"\nNote: If the path contains Korean characters, try running from cmd.exe instead of PowerShell")
        print(f"Or use the full path with proper encoding")
        sys.exit(1)
    
    # Check if input is SRT file and handle accordingly
    if input_file.lower().endswith('.srt'):
        if lang_option == "translate":
            # Translate SRT file (auto-detects Korean <-> English)
            input_dir = os.path.dirname(os.path.abspath(input_file))
            basename = get_basename(input_file)
            
            # Remove language suffix if present (.ko or .en)
            if basename.endswith('.ko'):
                basename = basename[:-3]
                output_srt = os.path.join(input_dir, f"{basename}.en.srt")
            elif basename.endswith('.en'):
                basename = basename[:-3]
                output_srt = os.path.join(input_dir, f"{basename}.ko.srt")
            else:
                # Auto-detect: try to read first few lines to determine language
                try:
                    with open(input_file, 'r', encoding='utf-8') as f:
                        sample = f.read(500)  # Read first 500 chars
                    import re
                    korean_pattern = re.compile(r'[가-힣]')
                    if korean_pattern.search(sample):
                        output_srt = os.path.join(input_dir, f"{basename}.en.srt")
                    else:
                        output_srt = os.path.join(input_dir, f"{basename}.ko.srt")
                except:
                    # Default to .ko.srt if detection fails
                    output_srt = os.path.join(input_dir, f"{basename}.ko.srt")
            
            print(f"\n=== Translating subtitles... ===")
            abs_input = os.path.abspath(input_file)
            abs_output = os.path.abspath(output_srt)
            python_cmd = get_python_cmd()
            translate_cmd = f'{python_cmd} translate_srt.py "{abs_input}" "{abs_output}"'
            if run_command(translate_cmd) != 0:
                print("\nERROR: Translation failed.")
                sys.exit(1)
            
            print(f"\n=== Done! Generated file: ===")
            print(f"{output_srt}")
            print("\nProcess completed.")
            return
        else:
            print(f"Error: Invalid option '{lang_option}' for SRT file.")
            print("Use 'translate' to translate English SRT to Korean")
            print("Use 'merge' with two SRT files to combine them")
            sys.exit(1)
    
    # Get input file directory for output files (save SRT next to video file)
    input_dir = os.path.dirname(os.path.abspath(input_file))
    basename = get_basename(input_file)
    wav_file = os.path.join(input_dir, f"{basename}.wav")
    
    print(f"\n=== 1) Extracting audio with FFmpeg... ===")
    # Use absolute paths to avoid encoding issues
    abs_input = os.path.abspath(input_file)
    abs_wav = os.path.abspath(wav_file)
    ffmpeg_cmd = f'ffmpeg -y -i "{abs_input}" -vn -acodec pcm_s16le "{abs_wav}"'
    if run_command(ffmpeg_cmd) != 0:
        print("\nERROR: FFmpeg failed to extract audio.")
        print(f"Input file: {abs_input}")
        print(f"Output file: {abs_wav}")
        sys.exit(1)
    
    if lang_option == "both":
        print(f"\n=== 2) Creating English subtitles with Whisper... ===")
        abs_wav = os.path.abspath(wav_file)
        # Output to input file directory
        whisper_cmd = f'whisper "{abs_wav}" --model medium --language en --output_format srt --output_dir "{input_dir}"'
        if run_command(whisper_cmd) != 0:
            print("\nERROR: Whisper failed to create subtitles.")
            sys.exit(1)
        
        en_srt = os.path.join(input_dir, f"{basename}.en.srt")
        ko_srt = os.path.join(input_dir, f"{basename}.ko.srt")
        output_srt = os.path.join(input_dir, f"{basename}.srt")
        
        print(f"\n=== 3) Converting English subtitles to Korean... ===")
        abs_en_srt = os.path.abspath(en_srt)
        abs_ko_srt = os.path.abspath(ko_srt)
        python_cmd = get_python_cmd()
        translate_cmd = f'{python_cmd} translate_srt.py "{abs_en_srt}" "{abs_ko_srt}"'
        if run_command(translate_cmd) != 0:
            print("\nERROR: Conversion failed.")
            sys.exit(1)
        
        print(f"\n=== 4) Combining subtitles (Korean + English)... ===")
        abs_output_srt = os.path.abspath(output_srt)
        merge_cmd = f'{python_cmd} merge_srt.py "{abs_ko_srt}" "{abs_en_srt}" "{abs_output_srt}"'
        if run_command(merge_cmd) != 0:
            print("\nERROR: Merge failed.")
            sys.exit(1)
        
        # Cleanup
        print(f"\n=== Cleaning up temporary files... ===")
        for temp_file in [wav_file, ko_srt, en_srt]:
            if os.path.exists(temp_file):
                os.remove(temp_file)
        
        print(f"\n=== Done! Generated file: ===")
        print(f"{output_srt}")
        
    elif lang_option == "ko":
        print(f"\n=== 2) Creating English subtitles with Whisper... ===")
        abs_wav = os.path.abspath(wav_file)
        # Output to input file directory
        whisper_cmd = f'whisper "{abs_wav}" --model medium --language en --output_format srt --output_dir "{input_dir}"'
        if run_command(whisper_cmd) != 0:
            print("\nERROR: Whisper failed to create subtitles.")
            sys.exit(1)
        
        en_srt = os.path.join(input_dir, f"{basename}.srt")
        tmp_srt = os.path.join(input_dir, f"{basename}.srt.tmp")
        
        print(f"\n=== 3) Converting English subtitles to Korean... ===")
        abs_en_srt = os.path.abspath(en_srt)
        abs_tmp_srt = os.path.abspath(tmp_srt)
        python_cmd = get_python_cmd()
        translate_cmd = f'{python_cmd} translate_srt.py "{abs_en_srt}" "{abs_tmp_srt}"'
        if run_command(translate_cmd) != 0:
            print("\nERROR: Conversion failed.")
            sys.exit(1)
        
        os.replace(tmp_srt, en_srt)
        
        # Cleanup
        print(f"\n=== Cleaning up temporary files... ===")
        if os.path.exists(wav_file):
            os.remove(wav_file)
        
        print(f"\n=== Done! Generated file: ===")
        print(f"{en_srt}")
        
    else:  # en
        print(f"\n=== 2) Creating English subtitles with Whisper... ===")
        abs_wav = os.path.abspath(wav_file)
        # Output to input file directory
        whisper_cmd = f'whisper "{abs_wav}" --model medium --language en --output_format srt --output_dir "{input_dir}"'
        if run_command(whisper_cmd) != 0:
            print("\nERROR: Whisper failed to create subtitles.")
            sys.exit(1)
        
        # Cleanup
        print(f"\n=== Cleaning up temporary files... ===")
        if os.path.exists(wav_file):
            os.remove(wav_file)
        
        output_srt = os.path.join(input_dir, f"{basename}.srt")
        print(f"\n=== Done! Generated file: ===")
        print(f"{output_srt}")
    
    print("\nProcess completed.")

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Extract basename from file path (handles Unicode properly)
"""
import sys
import os

if len(sys.argv) != 2:
    print("Usage: get_basename.py <filepath>")
    sys.exit(1)

filepath = sys.argv[1]
basename = os.path.splitext(os.path.basename(filepath))[0]
print(basename)

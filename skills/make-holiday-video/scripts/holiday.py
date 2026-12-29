#!/usr/bin/env python3
"""The video maker. Run it from the folder that holds scene.json.

  python3 holiday.py check                 is scene.json right? writes timeline.md
  python3 holiday.py still 0:20 1:50 ...   pictures of those moments
  python3 holiday.py preview               a short film of the best moments, with sound
  python3 holiday.py render                makes the video; run it again to continue
  python3 holiday.py deliver               checks the finished video and says what to do next

  python3 holiday.py help                  everything else
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine.cli import main

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

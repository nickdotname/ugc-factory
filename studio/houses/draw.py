"""Draws frames of a `houses` film: python draw.py plan.json OUT_DIR 0,1,2,...   (Blender's Python; called by houses_video.py)"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'history'), HERE]
import render

if __name__ == '__main__': render.main()

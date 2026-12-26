"""Specctra DSN for Freerouting. usage: kicad-python dsn.py board out.dsn [strip]   (strip = remove all tracks first)"""
import sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1])
if len(sys.argv) > 3:
    for t in list(b.GetTracks()): b.Delete(t)
print('dsn', pcbnew.ExportSpecctraDSN(b, sys.argv[2]))

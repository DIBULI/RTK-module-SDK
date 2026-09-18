"""Decode an existing prism-stm32-stream --record .pus file locally."""
import argparse
from rtk_module import Decoder

parser = argparse.ArgumentParser()
parser.add_argument("file")
args = parser.parse_args()
with open(args.file, "rb") as recording, Decoder() as decoder:
    while True:
        packet = recording.read(64)
        if not packet:
            break
        for event in decoder.feed(packet):
            if event.type == "position":
                print(event.position)
            elif event.type == "gap":
                print(event)

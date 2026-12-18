"""Small pixel badges drawn once per Event Editor window."""
import tkinter as tk

# Seven rows of seven bits, rendered at two pixels per bit.
BADGES = {
    'Script flow and timing': ('435579', [127,34,20,8,20,62,127]),  # hourglass
    'Flags and chapter progress': ('AC3749', [64,124,127,103,92,64,64]),
    'Camera and screen transitions': ('306A99', [28,127,119,107,119,127,0]),
    'Music and sound': ('724599', [3,31,17,17,23,119,112]),
    'Dialogue and relationships': ('08766F', [62,127,127,85,127,62,16]),
    'Unit loading and deployment': ('2D7080', [28,28,28,0,62,127,127]),
    'Unit slots and movement': ('3463AE', [8,28,8,127,8,28,8]),
    'Sprites and appearances': ('96487E', [8,9,28,127,28,72,8]),
    'Factions and AI': ('585391', [8,62,127,127,62,28,8]),
    'Castles and map changes': ('815839', [85,127,62,62,54,54,119]),
    'Items and money': ('936407', [28,34,73,73,73,34,28]),
    'Stats and results': ('357346', [1,1,5,5,21,21,127]),
    'Scripted battles and effects': ('AD3926', [65,99,54,28,42,119,65]),
    'Epilogue scenes': ('695645', [0,54,127,119,119,119,8]),
}


def make_badges(master):
    images = {}
    for name, (color, rows) in BADGES.items():
        image = tk.PhotoImage(master=master, width=20, height=20)
        image.put('#23344A', to=(0, 0, 20, 20))
        image.put('#'+color, to=(1, 1, 19, 19))
        for y, row in enumerate(rows):
            for x in range(7):
                if row & (64 >> x):
                    image.put('#FFF7DA', to=(3+2*x, 3+2*y, 5+2*x, 5+2*y))
        images[name] = image
    return images

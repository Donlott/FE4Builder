"""Remember the last successfully opened ROM without automatically loading it."""
import json
import os
from pathlib import Path
import tempfile
from rom import DATA_DIR,ROOT

SETTINGS=DATA_DIR/'rom-selector.json'


def last_rom():
    try:
        data=json.loads(SETTINGS.read_text(encoding='utf-8'))
        value=data.get('last_rom','') if isinstance(data,dict) else ''
        return value if isinstance(value,str) and '\0' not in value else ''
    except (OSError,ValueError):return ''


def initial_directory(value):
    try:
        directory=Path(value).expanduser().parent if value else ROOT
        while not directory.is_dir() and directory!=directory.parent:directory=directory.parent
        return directory if directory.is_dir() else ROOT
    except (OSError,ValueError):return ROOT


def remember(path):
    value=str(Path(path).resolve())
    SETTINGS.parent.mkdir(parents=True,exist_ok=True)
    handle,temporary=tempfile.mkstemp(prefix='rom-selector-',suffix='.tmp',dir=SETTINGS.parent)
    try:
        with os.fdopen(handle,'w',encoding='utf-8') as out:
            json.dump({'last_rom':value},out,indent=2)
        os.replace(temporary,SETTINGS)
    finally:
        if Path(temporary).exists():Path(temporary).unlink()
    return value

def _gate_art(master, path):
    """Read the gate backdrop without opening a project or creating history."""
    from types import SimpleNamespace
    import tkinter as tk
    try:
        from backgrounds import Background
        source = Path(path)
        if not source.is_file():
            return None
        header = source.stat().st_size - 0x800000
        if header not in (0, 512):
            return None
        with source.open('rb') as stream:
            data = stream.read(0x800000 + header)
        if not data.startswith(b'FIREEMBLEM4', header + 0xffc0):
            return None
        gate = Background(SimpleNamespace(data=data, header=header), 1)
        return tk.PhotoImage(master=master, data=gate.png()).zoom(3)
    except (OSError, ValueError, IndexError, KeyError, ImportError, tk.TclError):
        return None


def _skyline(canvas):
    """Draw a twilight castle for a first launch or unavailable artwork."""
    for x, y in [(44,52),(126,88),(214,30),(292,76),(477,41),(628,63),(702,29),(731,100)]:
        canvas.create_line(x-3,y,x+4,y,fill='#e8c579')
        canvas.create_line(x,y-4,x,y+5,fill='#e8c579')
    canvas.create_oval(337,22,431,116,fill='#e8c579',outline='')
    for offset, color in [(0,'#355271'), (33,'#243f5e')]:
        points = [(0,135),(90,95),(149,120),(213,80),(289,144),(478,135),
                  (551,89),(622,116),(697,76),(768,116)]
        canvas.create_polygon([(x,y+offset) for x,y in points]+[(768,230),(0,230)],
                              fill=color,outline='')
    for x, y in [(274,124),(326,92),(384,65),(442,92),(494,124)]:
        canvas.create_rectangle(x-18,y,x+18,210,fill='#142941',outline='')
        canvas.create_polygon(x-24,y,x,y-38,x+24,y,fill='#142941',outline='')
        for dx in (-8,4):
            canvas.create_rectangle(x+dx,y+8,x+dx+4,y+20,fill='#e8c579',outline='')
    canvas.create_rectangle(270,144,500,210,fill='#142941',outline='')


def build_rom_selector(app):
    import tkinter as tk
    from tkinter import ttk

    navy, gold, paper = '#142941', '#e8c579', '#f5f1e7'
    app.last_rom_path = last_rom()
    app.rom_selector = tk.Frame(app, bg=navy)
    card = tk.Frame(app.rom_selector, bg=paper, highlightthickness=2, highlightbackground=gold)
    card.pack(expand=True)
    banner = tk.Canvas(card, width=768, height=246, background='#1d3858', highlightthickness=0)
    banner.pack(fill='x')
    _skyline(banner)
    gate = banner.create_image(384, 88)
    banner.create_rectangle(0,176,768,246,fill=navy,outline='')
    banner.create_line(0,176,768,176,fill=gold,width=2)
    banner.create_text(26,210,text='FE4Builder',font=('Georgia',-34,'bold'),fill=paper,anchor='w')
    banner.create_text(742,212,text='GENEALOGY OF THE HOLY WAR',
                       font=('TkDefaultFont',-15,'bold'),fill=gold,anchor='e')

    panel = ttk.Frame(card, padding=(28,20,28,24))
    panel.pack(fill='x')
    panel.columnconfigure(0, weight=1)
    ttk.Label(panel,text='Choose a ROM',style='Title.TLabel').grid(row=0,column=0,sticky='w')
    ttk.Label(panel,text='Fire Emblem 4   /   .sfc or .smc').grid(row=1,column=0,sticky='w')
    browse = ttk.Button(panel,text='Browse for ROM…    Ctrl+O',style='Primary.TButton',
                        command=app.open_rom)
    browse.grid(row=0,column=1,rowspan=2,sticky='e',ipadx=8,ipady=6)
    ttk.Separator(panel).grid(row=2,column=0,columnspan=2,sticky='ew',pady=18)
    ttk.Label(panel,text='Last opened ROM',font=('TkDefaultFont',10,'bold')).grid(
        row=3,column=0,sticky='w')
    app.last_rom_label = ttk.Label(panel,wraplength=425)
    app.last_rom_label.grid(row=4,column=0,sticky='w',pady=(4,0))
    app.reopen_button = ttk.Button(panel,text='Open last ROM',
                                   command=lambda:app.open_rom(app.last_rom_path))
    app.reopen_button.grid(row=3,column=1,rowspan=2,sticky='ew',ipady=5)
    for button in (browse, app.reopen_button):
        button.bind('<Return>', lambda event: event.widget.invoke())

    def on_show(event):
        browse.focus_set()
        if app.last_rom_path != getattr(banner, 'art_path', ''):
            banner.art_path = app.last_rom_path
            banner.art = _gate_art(banner, app.last_rom_path)
            banner.itemconfigure(gate, image=banner.art or '')

    app.rom_selector.bind('<Map>',on_show)

"""Shared desktop palette. Keep native Tk font scaling and compact control sizes."""
from tkinter import ttk, font

NAVY = '#142941'
PAPER = '#f5f1e7'
GOLD = '#e8c579'
INK = '#20344a'
MUTED = '#536275'
LINE = '#c8bfae'
WHITE = '#fffefa'
BLUE = '#235574'


def install(root):
    style = ttk.Style(root)
    style.theme_use('clam')
    family = font.nametofont('TkDefaultFont', root=root).actual('family')
    root.configure(background=PAPER)
    for key, value in {
        '*Toplevel.background': PAPER, '*Canvas.background': PAPER,
        '*Listbox.background': WHITE, '*Listbox.foreground': INK,
        '*Listbox.selectBackground': BLUE, '*Listbox.selectForeground': 'white',
        '*Listbox.highlightColor': BLUE, '*Listbox.highlightBackground': LINE,
        '*Listbox.relief': 'flat', '*Listbox.borderWidth': 0,
        '*Text.background': WHITE, '*Text.foreground': INK,
        '*Text.selectBackground': BLUE, '*Text.selectForeground': 'white',
    }.items():
        root.option_add(key, value, 'widgetDefault')
    style.configure('.', background=PAPER, foreground=INK, bordercolor=LINE,
                    lightcolor=WHITE, darkcolor=LINE, focuscolor='#967031',
                    selectbackground=BLUE, selectforeground='white')
    style.configure('Title.TLabel', font=(family, 17, 'bold'), foreground=NAVY)
    for name, color in [('Subtitle', MUTED), ('Changed', '#905300'),
                        ('Error', '#a3292f'), ('Warning', '#805200')]:
        style.configure(name+'.TLabel', foreground=color)
    style.configure('TLabelframe', relief='solid', borderwidth=1)
    for name in ('TLabelframe.Label', 'Section.TLabel'):
        style.configure(name, foreground=BLUE, font=(family, 10, 'bold'))
    style.configure('Banner.TFrame', background=NAVY)
    style.configure('Brand.TLabel', background=NAVY, foreground=GOLD,
                    font=('Georgia', 17, 'bold'))
    style.configure('Trail.TLabel', background=NAVY, foreground='white',
                    font=(family, 10, 'bold'))
    style.configure('Footer.TLabel', background='#e7e1d4', foreground=INK)
    for name, base, hover, pressed, edge, text in (
        ('TButton', '#fffcf4', '#f9e9c1', '#ecd497', LINE, INK),
        ('Primary.TButton', BLUE, '#316888', NAVY, NAVY, 'white'),
        ('Banner.TButton', '#233e59', '#345978', '#102235', '#48637a', WHITE),
    ):
        style.configure(name, background=base, foreground=text, bordercolor=edge,
                        lightcolor=base, darkcolor=base, padding=(6, 4), width=-1,
                        focuscolor='#99712f' if name=='TButton' else GOLD)
        fill = [('disabled', '#e8e5dc' if name!='Banner.TButton' else NAVY),
                ('pressed', pressed), ('active', hover)]
        style.map(name, background=fill, lightcolor=fill, darkcolor=fill,
                  foreground=[('disabled', '#9daebe' if name=='Banner.TButton' else '#73777c')],
                  bordercolor=[('focus', '#b8893d'), ('active', '#b8893d')])
    for name in ('TEntry', 'TCombobox', 'TSpinbox'):
        style.configure(name, fieldbackground=WHITE, arrowcolor=NAVY, padding=3)
        style.map(name, fieldbackground=[('disabled','#e5e3dc'), ('readonly', WHITE)],
                  bordercolor=[('focus', BLUE), ('active', '#987235')])
    style.configure('Treeview', fieldbackground=WHITE, background=WHITE,
                    rowheight=max(23, font.nametofont('TkDefaultFont', root=root).metrics('linespace')+5))
    style.map('Treeview', background=[('selected', BLUE)], foreground=[('selected','white')])
    style.configure('Treeview.Heading', background='#e7e1d4', foreground=NAVY, padding=4)
    style.configure('TNotebook.Tab', padding=(9, 5))
    style.map('TNotebook.Tab', background=[('selected', NAVY), ('active', '#f4dfae')],
              foreground=[('selected', WHITE)], lightcolor=[('selected', NAVY)],
              darkcolor=[('selected', NAVY)])
    style.configure('TScrollbar', background='#d3ccbc', troughcolor='#ede9df', arrowcolor=INK)

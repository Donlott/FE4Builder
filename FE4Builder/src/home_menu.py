"""Grouped editor navigation with a cross-category search."""
import tkinter as tk
from tkinter import ttk


def build_home(app):
    home = ttk.Frame(app, padding=(16, 8))
    navy, gold, ivory = '#142941', '#e8c579', '#fffaf0'
    header = tk.Frame(home, bg=navy)
    header.pack(fill='x')
    tk.Frame(home, bg='#be9149', height=3).pack(fill='x', pady=(0, 10))
    portrait = tk.Label(header, bg=navy, bd=0)
    portrait.pack(side='left', padx=(12, 10))
    tk.Label(header, text='Editor directory', bg=navy, fg=ivory,
             font=('Georgia', 17, 'bold')).pack(side='left')
    search = tk.StringVar(master=home)
    ttk.Button(header, text='Clear', width=7, command=lambda: search.set('')).pack(
        side='right', padx=(8, 16))
    entry = ttk.Entry(header, textvariable=search, width=32)
    app.home_entry = entry
    entry.pack(side='right', pady=14)
    tk.Label(header, text='Find editor  /  Ctrl+F', bg=navy, fg=gold).pack(side='right', padx=10)
    tabs = ttk.Notebook(home)
    tabs.pack(fill='both', expand=True)

    def focus_search(event):
        if home.winfo_ismapped():
            entry.focus_set()
            entry.selection_range(0, 'end')
            return 'break'
    app.bind('<Control-f>', focus_search, add='+')
    entry.bind('<Escape>', lambda event: search.set(''))
    editor=lambda mode:lambda:app.show_editor(mode)
    groups={
        'Characters':[
            ('Character Editor','Playable characters, growths, equipment and promotion targets.',editor('Character Editor')),
            ('Class Editor','Class bases, growths, weapon ranks and sprite sheets.',editor('Class Editor')),
            ('Enemy Editor','Generic enemy classes, levels, equipment and identities.',editor('Enemy Editor')),
            ('Holy Character Editor','Individual stats, skills and holy blood for special enemies.',editor('Holy Character Editor'))],
        'Items':[
            ('Item Editor','Item types, player slots, appearances, icons and expansion.',app.edit_items),
            ('Shop Editor','Shop inventories and their shared item slots.',editor('Shop Editor')),
            ('Stat Bonus Editor','Add or edit weapon stat bonus profiles and shared ring amounts.',app.edit_stat_bonuses)],
        'Maps & Events':[
            ('Objectives & Progression','Existing seize / defeat triggers, ending events and global defeat rules.',app.edit_objectives),
            ('Event Editor','Edit chapter events, unit commands, dialogue, audio, camera routes and flags.',app.edit_events),
            ('Event Flag Manager','Name chapter and permanent flags, find references and open linked scripts.',app.edit_event_flags),
            ('Scripted Battle Editor','Edit the Prologue duel, dialogue and attack outcome.',app.edit_scripted_battle),
            ('AI Viewer','Inspect faction AI groups, behavior scripts, assigned units and shared uses.',app.view_ai),
            ('Reinforcement Editor','Change existing spawn positions, movement speeds and verified turn triggers.',app.edit_reinforcements),
            ('Recruitment & Conversations','Existing talk participants, dialogue links and recruitment commands.',app.edit_conversations),
            ('Map Editor','Paint terrain and resize chapter camera bounds.',app.edit_map),
            ('Map Army Editor','View deployments and drag units into position.',app.edit_army_map),
            ('Army Editor','Deployment records, groups, AI and equipment.',editor('Army Editor')),
            ('Village Rewards','Village item and stat rewards, plus additional visit gold.',app.edit_villages)],
        'Graphics & Text':[
            ('Icon Editor','Edit, import, add and optimize inventory and skill icons.',app.edit_icons),
            ('Menu Text Editor','Item names and descriptions, skills, class names, terrain, statuses and locations.',app.edit_menu_text),
            ('Portrait Editor','Preview, import and export full portrait sheets.',app.edit_portrait),
            ('Character Name Editor','Edit playable character names.',app.edit_name),
            ('Dialogue Editor','Chapter conversations, control tags and text previews.',app.edit_dialogue),
            ('Tileset Viewer / Exporter','Browse and export chapter tilesets.',app.view_tilesets),
            ('Music & Sound Player','Read-only native music, effect and word-command previews.',app.open_audio),
            ('Background Editor','Preview, export and replace the six dialogue backgrounds.',app.edit_background),
            ('Intro & Title Editor','Opening scenes, logos and title-screen graphics.',app.edit_intro)],
        'Advanced':[
            ('Character Settings','Promotion tables and other character-related modules.',editor('Character Settings')),
            ('Children Settings','Inheritance and other children-related modules.',editor('Children Settings')),
            ('Class Settings','Movement, terrain and other class-related modules.',editor('Class Settings')),
            ('Love Editor','Pairing and relationship tables.',editor('Love Editor')),
            ('Music & Other Tables','Music and miscellaneous Nightmare modules.',editor('Music & Other Tables')),
            ('Patches','Install or remove optional game-code features.',app.edit_patches)]}
    all_tools=[(category,*tool) for category,tools in groups.items() for tool in tools]
    app.home_tools=all_tools;app.home_tabs=tabs;app.home_search=search
    # Standing unit previews use (character ID, faction palette).
    units = {'Character Editor': (1, 0), 'Class Editor': (8, 0),
             'Enemy Editor': (69, 1), 'Holy Character Editor': (25, 1),
             'Army Editor': (3, 0), 'Map Army Editor': (6, 0),
             'Children Settings': (25, 0), 'Character Settings': (2, 0)}
    icons = {'Shop Editor': 32, 'Stat Bonus Editor': 106, 'Event Editor': 48,
             'Village Rewards': 74, 'AI Viewer': 35, 'Map Editor': 58,
             'Recruitment & Conversations': 22, 'Reinforcement Editor': 34,
             'Dialogue Editor': 59, 'Music & Sound Player': 36, 'Patches': 11}
    badges = []

    def refresh_art(event=None):
        if app.rom is None:
            return
        from portraits import Portrait, export_png
        from item_art import ItemArt
        try:
            face = Portrait(app.rom, 0)
            portrait.image = tk.PhotoImage(master=home, data=export_png(face.rows, face.colors))
            portrait.configure(image=portrait.image)
        except (ValueError, IndexError, tk.TclError, RuntimeError):
            portrait.configure(image='')
        from map_sprites import MapSprites
        sprites = MapSprites(app.rom)
        try:
            atlas = ItemArt(app.rom)
        except (ValueError, IndexError, KeyError, RuntimeError):
            atlas = None
        for badge, name, index in badges:
            try:
                if name in units:
                    rows, colors, _ = sprites.sprite(*units[name])
                    # Remove transparent padding around the standing sprite.
                    occupied = [i for i, row in enumerate(rows) if any(row)]
                    rows = rows[occupied[0]:occupied[-1]+1]
                elif atlas is not None:
                    rows, colors = atlas.icon(icons.get(name, index))
                else:
                    badge.configure(image='')
                    continue
                badge.image = tk.PhotoImage(master=home, data=export_png(rows, colors)).zoom(2)
                badge.configure(image=badge.image)
            except (ValueError, IndexError, KeyError, tk.TclError, RuntimeError):
                badge.configure(image='')
    app.refresh_home = refresh_art
    home.bind('<Map>', refresh_art)

    def cards(frame, tools):
        columns = 3 if len(tools) > 4 else 2
        canvas = tk.Canvas(frame, highlightthickness=0, height=1, width=1,
                           bg=ttk.Style(home).lookup('TFrame', 'background') or '#efe6d3')
        scroll = ttk.Scrollbar(frame, command=canvas.yview)
        canvas.pack(side='left', expand=True, fill='both')
        content = ttk.Frame(canvas)
        window = canvas.create_window(0, 0, anchor='nw', window=content)
        labels = []
        def layout(event):
            canvas.itemconfigure(window, width=event.width)
            for label in labels:
                label.configure(wraplength=max(80, event.width//columns-90))
            measure(content)
        def measure(event):
            canvas.configure(scrollregion=canvas.bbox(window))
            if content.winfo_height() > canvas.winfo_height():
                scroll.pack(side='right', fill='y')
            else:
                scroll.pack_forget()
                canvas.yview_moveto(0)
        canvas.bind('<Configure>', layout)
        content.bind('<Configure>', measure)
        def wheel(event):
            if content.winfo_height() > canvas.winfo_height():
                canvas.yview_scroll(-1 if event.num == 4 or event.delta > 0 else 1, 'units')
        def bind_wheel(widget):
            for key in ('<MouseWheel>', '<Button-4>', '<Button-5>'):
                widget.bind(key, wheel)
        bind_wheel(canvas)
        bind_wheel(content)
        for column in range(columns):
            content.columnconfigure(column, weight=1, uniform='tools')
        for i,(name, description, command) in enumerate(tools):
            card = tk.Frame(content, highlightthickness=1, highlightbackground='#c8b893',
                            bg=ivory, cursor='hand2')
            card.grid(row=i//columns, column=i%columns, sticky='nsew', padx=5, pady=5)
            badge = tk.Label(card, text=f'{i+1:02}', fg=gold, bg=navy, padx=4, pady=4)
            badge.pack(side='left', padx=(10, 8))
            badges.append((badge, name, i))
            title = tk.Button(card, text=name, anchor='w', bg=ivory, fg=navy,
                              activebackground='#f6e7c4', activeforeground=navy,
                              font=('Segoe UI', 10, 'bold'), bd=0, relief='flat',
                              highlightcolor='#987026', highlightbackground=ivory,
                              command=command, justify='left', padx=0, pady=2)
            title.pack(fill='x', padx=(0, 8), pady=(14, 0))
            detail = tk.Label(card, text=description, anchor='nw', justify='left',
                              bg=ivory, fg='#465663', padx=2, pady=0)
            detail.pack(fill='both', expand=True, padx=(0, 8), pady=(3, 14))
            labels.extend((title, detail))
            title.bind('<Return>', lambda event, run=command: run())
            def reveal(event, card=card):
                y = card.winfo_y()
                if y < canvas.canvasy(0) or y+card.winfo_height() > canvas.canvasy(canvas.winfo_height()):
                    canvas.yview_moveto(y / max(1, content.winfo_height()))
            title.bind('<FocusIn>', reveal)
            card.bind('<Enter>', lambda event, c=card: c.configure(highlightbackground='#926726'))
            card.bind('<Leave>', lambda event, c=card: c.configure(highlightbackground='#c8b893'))
            for widget in (card, badge, detail):
                widget.bind('<ButtonRelease-1>', lambda event, run=command: run())
            for widget in (card, badge, detail, title):
                bind_wheel(widget)
    for category,tools in groups.items():
        frame=ttk.Frame(tabs,padding=8);tabs.add(frame,text=category);cards(frame,tools)
    results=ttk.Frame(tabs,padding=8)
    previous=[None]
    listing = tk.Listbox(results, font='TkDefaultFont', exportselection=False,
                         activestyle='none', bg=ivory, fg=navy, selectbackground=navy,
                         selectforeground=ivory, bd=0)
    matches = []
    def open_selected(event=None):
        if matches and listing.curselection() and tabs.select() == str(results):
            matches[listing.curselection()[0]][3]()
    def focus_results(event):
        if matches and tabs.select() == str(results):
            listing.focus_set()
            return 'break'
    entry.bind('<Return>', open_selected)
    entry.bind('<Down>', focus_results)
    listing.bind('<Escape>', lambda event: (search.set(''), entry.focus_set()))
    listing.bind('<Double-1>', open_selected)
    listing.bind('<Return>', open_selected)
    launch = ttk.Button(results, text='Open selected editor', command=open_selected)
    launch.pack(side='bottom', anchor='w', pady=8)
    scroll = ttk.Scrollbar(results, command=listing.yview)
    scroll.pack(side='right', fill='y')
    listing.config(yscrollcommand=scroll.set)
    listing.pack(fill='both', expand=True)
    def filter_tools(*_):
        query=search.get().strip().casefold()
        if not query:
            if str(results) in tabs.tabs():tabs.forget(results)
            if previous[0] in tabs.tabs():tabs.select(previous[0])
            return
        if str(results) not in tabs.tabs():previous[0]=tabs.select();tabs.add(results,text='Search results')
        listing.delete(0, 'end')
        words = query.split()
        matches[:] = [tool for tool in all_tools
                      if all(word in ' '.join(tool[:3]).casefold() for word in words)]
        matches.sort(key=lambda tool: not tool[1].casefold().startswith(query))
        for category, name, description, _ in matches:
            listing.insert('end', f'  {name}    /    {category}    -    {description}')
        if matches:
            listing.selection_set(0)
            listing.activate(0)
        else:
            listing.insert('end', '  No matches. Try a shorter search or press Escape to clear.')
        launch.configure(state='normal' if matches else 'disabled')
        tabs.select(results)
    search.trace_add('write',filter_tools)
    return home

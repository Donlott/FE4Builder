"""Chapter command editor with fixed-size structural drafts."""
from event_structure import ScriptDraft
import tkinter as tk
from tkinter import ttk,messagebox
from rom import number
from events import hex_dump,CHAPTERS
from event_categories import command_groups
from event_badges import make_badges
from event_commands import EventCommands,SCRIPTED_ACTIONS,SCRIPTED_BATTLES,catalogue,FIELDS,HELP,schema,character_options,audio_kind,audio_options,deployment_options,talk_options,BACKGROUNDS,CASTLE_NAMES,CASTLE_NAME_COLORS,ITEM_GRANT_COMMANDS,FACTION_GROUP_COMMANDS,FACTION_AI_COMMANDS,FACTION_HOSTILITY,faction_groups,unit_groups,group_units
from ui_common import ask_unsaved,scrollable_frame

class EventCommandWindow(tk.Toplevel):
    def __init__(self,app,event_id=None):
        super().__init__(app);self.app=app;self.rom=app.rom;self.current=None;self.model=None;self.command=None;self.variables=[];self.field_options=[];self.drafts={};self.loaded={};self._parameter_reset=None
        self.title('FE4Builder — Event Editor');self.geometry('1200x780');self.minsize(940,620)
        self.refresh_entries()
        self.names=character_options(self.rom)
        self.transient(app);self.grab_set()
        top=ttk.Frame(self,padding=12);top.pack(fill='x')
        ttk.Label(top,text='Event Editor',style='Title.TLabel').pack(side='left')
        from event_flag_window import FlagManager
        ttk.Button(top,text='Event Flag Manager',command=lambda:FlagManager(app,self)).pack(side='left',padx=12)
        ttk.Button(top,text='Write to ROM',style='Primary.TButton',command=self.save).pack(side='right')
        ttk.Button(top,text='Save & Launch (F5)',command=self.launch).pack(side='right',padx=8)
        ttk.Label(self,text='New event creates a chapter trigger. Insert commands before End Event. Custom events have a fixed 1,024-byte limit.',padding=(12,0)).pack(anchor='w')
        body=ttk.Panedwindow(self,orient='horizontal');body.pack(fill='both',expand=True,padx=12,pady=8)
        left=ttk.Frame(body,padding=(0,0,6,0));body.add(left,weight=1)
        ttk.Label(left,text='Chapter',font='TkHeadingFont').pack(anchor='w')
        self.chapter=ttk.Combobox(left,state='readonly',values=CHAPTERS,width=25);self.chapter.current(0);self.chapter.pack(fill='x',pady=4)
        tools=ttk.Frame(left)
        tools.pack(fill='x',pady=3)
        ttk.Button(tools,text='New event...',command=self.new_event).pack(side='left',expand=True,fill='x')
        self.trigger_button=ttk.Button(tools,text='Edit trigger...',command=lambda:self.new_event(True),state='disabled')
        self.trigger_button.pack(side='left',expand=True,fill='x',padx=(4,0))
        self.chapter.bind('<<ComboboxSelected>>',self.change_chapter)
        ttk.Label(left,text='Name, ID or command  (Ctrl+F)',wraplength=184).pack(anchor='w',pady=(4,2))
        search_row=ttk.Frame(left);search_row.pack(fill='x')
        self.search=tk.StringVar();self.search_box=ttk.Entry(search_row,textvariable=self.search,width=12)
        self.search_box.pack(side='left',fill='x',expand=True)
        ttk.Button(search_row,text='Clear',width=5,command=lambda:self.search.set('')).pack(side='right',padx=(4,0))
        self.bind('<Control-f>',self.focus_search)
        self.search_box.bind('<Escape>',lambda _:self.search.set(''))
        self.search.trace_add('write',lambda *_:self.populate())
        self.results=tk.StringVar()
        ttk.Label(left,textvariable=self.results,font='TkHeadingFont').pack(anchor='w',pady=(10,4))
        frame=ttk.Frame(left);frame.pack(fill='both',expand=True)
        self.list=tk.Listbox(frame,exportselection=False,width=32);bar=ttk.Scrollbar(frame,command=self.list.yview)
        horizontal=ttk.Scrollbar(frame,orient='horizontal',command=self.list.xview);horizontal.pack(side='bottom',fill='x')
        bar.pack(side='right',fill='y');self.list.config(yscrollcommand=bar.set,xscrollcommand=horizontal.set);self.list.pack(fill='both',expand=True)
        self.list.bind('<<ListboxSelect>>',self.select)
        right_shell=ttk.Frame(body);body.add(right_shell,weight=3)
        self.tabs=ttk.Notebook(right_shell);self.tabs.pack(fill='both',expand=True)
        right=ttk.Frame(self.tabs,padding=(8,6));self.tabs.add(right,text='Commands')
        self.reference_text=self.text_tab('Reference & live bytes')
        self.triggers_text=self.text_tab('Chapter triggers')
        self.heading=tk.StringVar();ttk.Label(right,textvariable=self.heading,font=('Segoe UI',12,'bold')).pack(fill='x')
        self.size_info=tk.StringVar()
        ttk.Label(right,textvariable=self.size_info,justify='left',wraplength=640).pack(anchor='w')
        tools=ttk.Frame(right)
        tools.pack(fill='x',pady=(3,0))
        self.structure_buttons={}
        for action,label in [('insert','Insert…'),('delete','Delete'),('duplicate','Duplicate'),
                             ('up','Move up'),('down','Move down')]:
            button=ttk.Button(tools,text=label,width=len(label)+2,state='disabled',
                              command=lambda op=action:self.edit_structure(op))
            button.pack(side='left',padx=(0,3))
            self.structure_buttons[action]=button
        self.capacity=tk.StringVar()
        ttk.Label(tools,textvariable=self.capacity).pack(side='left',padx=4)
        frame=ttk.Frame(right);frame.pack(fill='both',expand=True,pady=8)
        self.badges = make_badges(self)
        self.categories = {key:name for name, keys in command_groups(HELP).items() for key in keys}
        style = ttk.Style(self)
        style.layout('Command.Treeview.Item', [('Treeitem.padding', {'sticky':'nswe', 'children':[
            ('Treeitem.image', {'sticky':''})]})])
        self.commands=ttk.Treeview(frame,columns=('state','address','command','size'),
                                   displaycolumns=('state','address','size','command'),show='tree headings',
                                   style='Command.Treeview',selectmode='browse',height=6)
        self.commands.heading('#0',text='Type')
        self.commands.column('#0',width=46,minwidth=46,stretch=False,anchor='center')
        for name,title,width in [('state','Status',88),('address','PC address',95),('size','Bytes',54),('command','Command / loaded parameters',380)]:
            anchor='w' if name=='command' else 'center'
            self.commands.heading(name,text=title,anchor=anchor);self.commands.column(name,width=width,stretch=name=='command',anchor=anchor)
        self.commands.tag_configure('readonly',foreground='#586274')
        self.commands.tag_configure('pending',background='#fae6ac',foreground='#603d0f')
        bar=ttk.Scrollbar(frame,command=self.commands.yview);bar.pack(side='right',fill='y')
        self.commands.config(yscrollcommand=bar.set);self.commands.pack(fill='both',expand=True)
        self.commands.bind('<<TreeviewSelect>>',self.select_command)
        shell=ttk.Frame(right,height=190);shell.pack(fill='both',expand=True)
        self.parameters=scrollable_frame(shell,padding=8);self.parameter_canvas=self.parameters.master
        self.parameter_canvas.configure(height=145,width=300)
        self.command_heading=tk.StringVar()
        self.command_label=ttk.Label(self.parameters,textvariable=self.command_heading,font=('Segoe UI',11,'bold'),compound='left')
        self.command_label.pack(anchor='w')
        self.help=tk.StringVar();self.help_label=ttk.Label(self.parameters,textvariable=self.help,wraplength=680,justify='left',anchor='nw')
        self.fields=ttk.Frame(self.parameters);self.fields.pack(fill='x')
        self.help_label.pack(anchor='w',pady=8)
        self.raw=tk.StringVar();self.raw_label=ttk.Label(self.parameters,textvariable=self.raw,font=('Consolas',10),wraplength=680,justify='left');self.raw_label.pack(anchor='w',pady=8)
        self.parameters.bind('<Configure>',self.wrap_parameter_help,add='+')
        actions=ttk.Frame(right);actions.pack(side='bottom',fill='x',pady=6,before=frame)
        self.dialogue_button=ttk.Button(actions,text='Open in Dialogue Editor…',command=self.open_dialogue,state='disabled')
        self.ai_button=ttk.Button(actions,text='Inspect selected AI…',command=self.inspect_ai,state='disabled')
        self.audio_button=ttk.Button(actions,text='Preview audio…',command=self.preview_audio,state='disabled')
        ttk.Button(actions,text='Reload script',command=self.reload).pack(side='left')
        ttk.Button(actions,text='Undo ROM',command=lambda:self.history(False)).pack(side='left',padx=6)
        ttk.Button(actions,text='Redo ROM',command=lambda:self.history(True)).pack(side='left')
        linked=ttk.Frame(right);linked.pack(side='bottom',fill='x',before=actions)
        for label,kind in [('Reinforcements','reinforcements'),('Conversations','conversations'),('Objectives','objectives'),('Village Rewards','villages')]:
            ttk.Button(linked,text=label,command=lambda k=kind:self.open_linked(k)).pack(side='left',padx=3)
        self.status=tk.StringVar();ttk.Label(self,textvariable=self.status,padding=8,wraplength=900,background='#142941',foreground='#fff4d6').pack(side='bottom',fill='x',before=body)
        self.visible=[]
        self.focus_event(event_id if event_id is not None else self.entries[0]['id'])
        self.protocol('WM_DELETE_WINDOW',self.close);self.bind('<F5>',lambda _:self.launch())

    def text_tab(self,title):
        frame=ttk.Frame(self.tabs);self.tabs.add(frame,text=title)
        text=tk.Text(frame,wrap='none',font=('Consolas',10),state='disabled')
        y=ttk.Scrollbar(frame,command=text.yview);y.pack(side='right',fill='y')
        x=ttk.Scrollbar(frame,orient='horizontal',command=text.xview);x.pack(side='bottom',fill='x')
        text.config(yscrollcommand=y.set,xscrollcommand=x.set);text.pack(fill='both',expand=True)
        return text

    def put(self,text,value):
        text.config(state='normal');text.delete('1.0','end');text.insert('1.0',value);text.config(state='disabled')

    def focus_search(self,_):
        self.search_box.focus_set()
        self.search_box.selection_range(0,'end')
        return 'break'

    def refresh_entries(self):
        from custom_events import extras
        from event_structure import decode
        self.entries=list(catalogue()['entries'])
        try:
            for e in extras(self.rom):
                at=self.rom.header+e['profile']['start']
                raw=self.rom.data[at:at+e['profile']['length']]
                self.entries.append(dict(e,commands=decode(e,bytes(raw))))
        except ValueError as error:
            messagebox.showerror('Custom events unavailable',str(error),parent=self)

    def new_event(self,edit=False):
        from custom_event_window import TriggerWindow
        if self.app.rom is not self.rom or not self.settle():return
        if self.pending():self.load(self.current)
        try:return TriggerWindow(self,self.entries[self.current] if edit else None)
        except ValueError as error:messagebox.showerror('Cannot configure event',str(error),parent=self)

    def populate(self):
        query=self.search.get().strip().casefold();chapter=self.chapter.current()
        self.visible=[i for i,e in enumerate(self.entries) if e['chapter']==chapter and query in (f"{e['id']:03X} {e['id']} "+e['label']+' '+e.get('source','')+' '+' '.join(c['name'] for c in e['commands'])).casefold()]
        self.visible.sort(key=lambda i:self.entries[i]['id'])
        count=len(self.visible)
        self.results.set('No matching events' if not count else f'{count} event'+('s' if count!=1 else ''))
        self.list.delete(0,'end')
        self.list.xview_moveto(0)
        for i in self.visible:
            e=self.entries[i];count=sum(c['editable'] for c in e['commands'])
            from event_storage import FIRST,END,TABLE,read
            at=TABLE+self.rom.header+3*e['id']
            start=int.from_bytes(self.rom.data[at:at+3],'little')
            size=f"{e['profile']['length']} B"
            if 'custom' in e:
                size='Custom' if e['settings']['enabled'] else 'Disabled'
            elif FIRST<=start<END:
                try:
                    from event_structure import decode
                    live,raw=read(self.rom,e,start)
                    count=sum(c['editable'] for c in decode(live,raw))
                    size=f'{len(raw)} B · Relocated'
                except ValueError:size='Unverified'
            self.list.insert('end',f"{e['id']:03X} · {size} · {e['label']} ({count} editable)")
        if self.current in self.visible:
            row=self.visible.index(self.current)
            self.list.selection_set(row);self.list.see(row)

    def change_chapter(self,_=None):
        if not self.settle():
            if self.current is not None:self.chapter.current(self.entries[self.current]['chapter'])
            return
        self.search.set('');self.populate()
        if self.visible:
            self.list.selection_set(0);self.load(self.visible[0]);self.tabs.select(0)

    def focus_event(self,event_id,address=None):
        index=next((i for i,e in enumerate(self.entries) if e['id']==event_id),None)
        if index is None:return False
        if self.current is not None and not self.settle():return False
        self.chapter.current(self.entries[index]['chapter']);self.search.set('');self.populate()
        self.list.selection_clear(0,'end');self.list.selection_set(self.visible.index(index));self.list.see(self.visible.index(index));self.load(index)
        if address is not None:self.focus_reference(address)
        return True

    def show_reference(self,index):
        from events import catalogue as references,inspect
        entry=self.entries[index]
        custom='custom' in entry
        self.trigger_button.configure(state='normal' if custom else 'disabled')
        if custom:
            start=entry['profile']['start']
            self.reference_start=start
            self.reference_line=3
            at=self.rom.header+start
            self.put(self.reference_text,entry['source']+'\n\n'+hex_dump(self.rom.data[at:at+entry['profile']['length']],start))
            self.put(self.triggers_text,entry['source']+'\n\nUse Edit trigger to change these settings. Empty scripts are inactive.')
            return
        source=next(e for e in references()['events'] if e['id']==entry['id'])
        try:
            state=inspect(self.rom,source)
            heading='Reference annotation (may differ after edits). Live ROM bytes follow.\n\n'+source['source']+'\n\nLive ROM bytes:\n'
            self.reference_start=state['start'];self.reference_line=heading.count('\n')+1
            self.put(self.reference_text,heading+hex_dump(state['raw'],state['start']))
        except ValueError as error:self.put(self.reference_text,str(error)+'\n\n'+source['source'])
        trigger=references()['chapters'][entry['chapter']]
        try:
            state=inspect(self.rom,trigger,True)
            self.put(self.triggers_text,'Chapter conditions / actions (reference annotation; editing is in linked tools).\n\n'+trigger['source']+'\n\nLive ROM bytes:\n'+hex_dump(state['raw'],state['start']))
        except ValueError as error:self.put(self.triggers_text,str(error)+'\n\n'+trigger['source'])

    def focus_reference(self,address):
        self.tabs.select(self.reference_text.master)
        if self.model:
            n=next((n for n,c in enumerate(self.model.commands) if self.model.profile['start']+c['offset']<=address<self.model.profile['start']+c['offset']+c['size']),None)
            if n is not None:self.commands.selection_set(str(n));self.commands.see(str(n));self.select_command()
        start=getattr(self,'reference_start',address)
        if address>=start:
            # Custom live grants can be beyond the historical inspection span.
            end=min(len(self.rom.data)-self.rom.header,max(start+self.entries[self.current]['profile']['length'],address+7))
            heading='Live event bytes (reference annotations are on the Chapter triggers tab).\n'
            self.put(self.reference_text,heading+hex_dump(bytes(self.rom.data[start+self.rom.header:end+self.rom.header]),start))
            line=2+(address-start)//16
            self.reference_text.tag_configure('item-slot-reference',background='#ffe6a3',foreground='#151515')
            self.reference_text.tag_add('item-slot-reference',f'{line}.0',f'{line}.end');self.reference_text.see(f'{line}.0')

    def remember_command(self):
        if self.command in self.drafts:
            self.drafts[self.command]=tuple(str(options.get(var.get(),var.get())) for var,options in zip(self.variables,self.field_options))
            item=str(self.command)
            if self.commands.exists(item):
                changed=self.row_changed(self.command)
                self.commands.set(item,'state','Pending' if changed else 'Editable')
                self.commands.item(item,tags=('pending',) if changed else ())
    def pending(self):
        self.remember_command();return self.model is not None and (self.structure.dirty or self.drafts!=self.loaded)
    def settle(self):
        if not self.pending():return True
        answer=ask_unsaved(self,'Write the staged event command changes to the opened ROM?')
        return False if answer is None else self.save() if answer else True
    def select(self,_=None):
        selected=self.list.curselection()
        if not selected:return
        index=self.visible[selected[0]]
        if index==self.current:return
        if self.settle():self.load(index)
        else:
            self.list.selection_clear(0,'end')
            if self.current not in self.visible:self.search.set('')
            if self.current in self.visible:self.list.selection_set(self.visible.index(self.current))
    def load(self,index):
        self.capacity.set('')
        for button in self.structure_buttons.values():button.configure(state='disabled')
        self.current=index;self.model=None;self.command=None;self.variables=[];self.field_options=[];self.drafts={};self.loaded={}
        self.commands.delete(*self.commands.get_children());self.command_label.configure(image='');self.command_heading.set('');self.help.set('');self.raw.set('')
        self.clear_parameter_fields()
        self.audio_button.config(state='disabled');self.ai_button.config(state='disabled');self.dialogue_button.config(state='disabled')
        for button in (self.dialogue_button,self.ai_button,self.audio_button):button.pack_forget()
        self.heading.set(self.entries[index]['label'])
        self.size_info.set('Current size unknown · Event layout could not be verified.')
        self.show_reference(index)
        try:
            self.structure=ScriptDraft(EventCommands(self.rom,index))
            self.model=self.structure.model
        except ValueError as error:
            self.status.set('Editing disabled: '+str(error));self.tabs.select(self.reference_text.master);return
        for i,c in enumerate(self.model.commands):
            if c['editable']:self.drafts[i]=tuple(map(str,self.model.values(i)))
        self.loaded=self.drafts.copy()
        self.render_commands(next(iter(self.drafts),0))
        if not self.model.commands:
            self.status.set('Read-only layout: '+self.model.entry.get('unsupported','No decoded commands.'));self.tabs.select(self.reference_text.master);return
        if 'custom' in self.model.entry:
            self.status.set('Insert commands before End Event and write to ROM. Empty scripts stay inactive.')
            return
        self.status.set('Insert adds before the selection. Fixed commands separate sections. Overflow stages relocation without expanding the ROM.')

    def row_changed(self,index):
        base=self.structure.base
        if index>=len(base.commands) or self.model.commands[index]!=base.commands[index]:return True
        if self.drafts.get(index)!=self.loaded.get(index):return True
        c=base.commands[index]
        span=slice(c['offset'],c['offset']+c['size'])
        return self.model.snapshot[span]!=base.snapshot[span]

    def render_commands(self,selected):
        self.command=None
        self.variables=[];self.field_options=[]
        self.commands.delete(*self.commands.get_children())
        self.size_info.set(event_size_summary(self.model))
        for i,c in enumerate(self.model.commands):
            changed=self.row_changed(i)
            state='Pending' if changed else 'Editable' if c['editable'] or c['opcode'] in (2,3,4) else 'Read-only'
            tags=('pending',) if changed else () if c['editable'] or c['opcode'] in (2,3,4) else ('readonly',)
            self.commands.insert('','end',iid=str(i),image=self.badges[self.categories[schema(c)]],tags=tags,
                                 values=(state,f'{self.model.profile["start"]+c["offset"]:06X}',self.model.describe(i),c['size']))
        if self.model.commands:
            self.commands.selection_set(str(selected));self.commands.see(str(selected));self.select_command()

    def edit_structure(self,action,template=None):
        if self.model is None or self.command is None:return
        self.remember_command()
        if action=='insert' and template is None:
            from event_picker import CommandPicker
            return CommandPicker(self,self.structure.bounds(self.command)[-1])
        try:
            selected,self.drafts=self.structure.edit(self.command,action,self.drafts,template)
        except ValueError as error:
            messagebox.showinfo('Command edit unavailable',str(error),parent=self)
            return
        self.render_commands(selected)
        if self.structure.base.profile['start']!=self.model.profile['start']:
            self.status.set('Relocation pending. The original event stays intact. Write to ROM updates only the selected event pointer.')
        elif self.structure.waits:
            self.status.set(f'{self.structure.waits} B left before fixed commands. Fill this space or saving will add Yield commands, which may delay the scene.')
        else:
            self.status.set('Staged command changes. Review parameters before writing. Reload script discards the draft.')
    def select_command(self,_=None):
        selected=self.commands.selection()
        if not selected or self.model is None:return
        index=int(selected[0])
        if index==self.command:return
        self.remember_command();self.command=index;self.variables=[];self.field_options=[]
        first,last,_,_,_,free=self.structure.bounds(index)
        self.capacity.set(f'Section · {free} B free'+(' · Fixed' if index==last else ''))
        for op,enabled in [('insert',True),('delete',index<last),('duplicate',index<last),
                           ('up',first<index<last),('down',index+1<last)]:
            self.structure_buttons[op].configure(state='normal' if enabled else 'disabled')
        self.clear_parameter_fields()
        if self._parameter_reset is not None:
            self.after_cancel(self._parameter_reset);self._parameter_reset=None
        c=self.model.commands[index];self.dialogue_button.config(state='normal' if c['opcode'] in (0x0c,0x14) and not c.get('shared_scene') and 'growth' not in self.model.entry else 'disabled');self.ai_button.config(state='normal' if c['opcode']==0x24 else 'disabled')
        category=self.categories[schema(c)]
        self.command_label.configure(image=self.badges[category])
        self.command_heading.set(f'  {category} · {index+1} · '+c['name'].replace('_',' ').title())
        self.audio_button.config(state='normal' if c['opcode'] in (0x0e,0x11,0x12) else 'disabled')
        for button in (self.dialogue_button,self.ai_button,self.audio_button):
            if button.instate(['disabled']):button.pack_forget()
            else:button.pack(side='right',padx=4)
        self.help.set(HELP.get(schema(c),'Read-only command. Use the linked dialogue, reinforcement, conversation or objective editor where supported.'))
        if c.get('shared_scene') or ('growth' in self.model.entry and c['opcode'] in (12,20)):
            self.help.set('Inserted dialogue references an existing non-private scene. Choose the scene with Find dialogue.\n'+self.help.get())
        if c['opcode'] in (2,3,4):
            from event_picker import BranchPicker
            target=self.structure.links()[index]
            self.fields.pack(fill='x',before=self.help_label)
            ttk.Label(self.fields,text=self.model.describe(index),wraplength=320).grid(row=0,column=0,columnspan=2,sticky='w')
            def follow():
                self.commands.selection_set(str(target))
                self.commands.see(str(target))
                self.select_command()
            ttk.Button(self.fields,text='Change destination...',command=lambda:BranchPicker(self,c['opcode'],redirect=True)).grid(row=1,column=0,pady=4)
            ttk.Button(self.fields,text='Go to row',command=follow).grid(row=1,column=1,padx=4)
            self.raw.set('')
            self._parameter_reset=self.after_idle(self.reset_parameter_view)
            return
        if not c['editable']:
            raw=self.model.snapshot[c['offset']:c['offset']+c['size']]
            self.raw.set('Loaded command bytes (read-only):\n'+hex_dump(raw,self.model.profile['start']+c['offset']))
            self._parameter_reset=self.after_idle(self.reset_parameter_view);return
        if FIELDS.get(schema(c)):self.fields.pack(fill='x',before=self.help_label)
        scripted=schema(c) in SCRIPTED_ACTIONS.values()
        if scripted:
            offset=c['offset']
            extra='No target ($FFFF)'
            if c['action']==11:
                ttk.Button(self.fields,text='Scripted Battle Editor...',command=self.open_scripted_battle).grid(row=5,column=0,columnspan=2,sticky='w',pady=4)
                pointer=int.from_bytes(self.model.snapshot[offset+9:offset+11],'little')
                extra=f'Battle pointer ${pointer:04X} (event bank)'
            ttk.Label(self.fields,text=f"Locked: Action type ${c['action']:02X}    {extra}",style='Subtitle.TLabel').grid(row=0,column=0,columnspan=2,sticky='w')
        meteor_tabs={}
        meteor_rows={}
        if schema(c)=='asm_belhalla_meteors':
            ttk.Label(self.fields,text='Missing caster warning: every caster tile must contain a deployed unit or the sequence may hang.',wraplength=620,foreground='#a12c20').grid(row=0,column=0,columnspan=2,sticky='w',pady=(0,8))
            notebook=ttk.Notebook(self.fields)
            notebook.grid(row=1,column=0,columnspan=2,sticky='ew')
            for title in ('Casters','Wave 1','Wave 2','Wave 3','Wave 4','Wave 5'):
                page=ttk.Frame(notebook,padding=8)
                notebook.add(page,text=title)
                meteor_tabs[title]=page
                meteor_rows[title]=0
        for i,(label,offset,size,low,high) in enumerate(FIELDS.get(schema(c),[])):
            field_parent=self.fields
            field_row=i+int(scripted)
            if meteor_tabs:
                title='Casters' if label.startswith('Caster') else ' '.join(label.split()[:2])
                field_parent=meteor_tabs[title]
                field_row=meteor_rows[title]
                meteor_rows[title]+=1
            ttk.Label(field_parent,text=label if (c['opcode']==0x42 and i==1) or (c['opcode']==0x0d and i<2) else label+f' ({low}–{high})').grid(row=field_row,column=0,sticky='w',padx=(0,12),pady=4)
            options={f'{name} (0x{value:04X})':value for value,name in self.names.items()} if schema(c)=='character_sprite' else {}
            if schema(c)=='asm_belhalla_meteors' and label.endswith('direction'):
                from event_commands import BELHALLA_DIRECTIONS
                options={name:value for value,name in BELHALLA_DIRECTIONS.items()}
                old=self.model.values(index)[i]
                if old not in options.values():options[f'Existing direction code {old}']=old
            if schema(c)=='set_faction_hostility' and i==0:
                options={name:value for value,name in FACTION_HOSTILITY.items()}
                old=self.model.values(index)[i]
                if old not in FACTION_HOSTILITY:options[f'Existing value (${old:02X})']=old
            if schema(c) in SCRIPTED_BATTLES:
                if i % 3==0:options={'Event Unit Slot 1 attacks':0,'Event Unit Slot 2 attacks':1}
                elif i % 3==1:options={'Hit':0,'Miss':1}
            if schema(c) in ('asm_warp_in','asm_warp_out','asm_ch8_warp_in','asm_ch8_warp_out') and i==3:
                from event_commands import WARP_IN_COLORS
                known=dict(WARP_IN_COLORS)
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown palette'
                options={f'{name} [ID {value}]':value for value,name in known.items()}
            if schema(c) in ('asm_warp_in','asm_warp_out','asm_ch8_warp_in','asm_ch8_warp_out') and i==0:
                from event_commands import warp_in_classes
                known=warp_in_classes(self.rom)
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown class'
                options={f'{name} [ID {value}]':value for value,name in known.items()}
            if schema(c)=='asm_training_check' and i in (0,2):
                from event_commands import undeploy_options
                known=undeploy_options(self.rom)
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown character'
                options={f'{name} [ID {value}]':value for value,name in known.items()}
            if schema(c) in ('asm_parent_talk','asm_father_match','asm_candidate_talk'):
                from event_commands import undeploy_options
                known={key:name for key,name in undeploy_options(self.rom).items() if low<=key<=high}
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown character'
                options={f'{name} [ID {value}]':value for value,name in known.items()}
            if schema(c)=='asm_alive_range':
                from event_commands import GENERATION_NAMES
                known={slot:'Player' if slot==0 else f'Faction slot {slot}' for slot in range(7)} if i==0 else {identity:f'{name} — Generation ID {identity}' for identity,name in enumerate(GENERATION_NAMES,1)}
                old=self.model.values(index)[i]
                if old not in known:known[old]=f'Existing value {old}'
                options={f'{name} [{value}]':value for value,name in known.items()}
            if schema(c)=='asm_fallback_weapon':
                from event_commands import undeploy_options,player_item_options
                known=undeploy_options(self.rom) if i==0 else player_item_options(self.rom)
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown value'
                options={f'{name} [ID ${value:04X}]':value for value,name in known.items()}
            if schema(c)=='asm_check_item':
                from event_commands import undeploy_options,check_item_options
                known=undeploy_options(self.rom) if i==0 else check_item_options(self.rom)
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown value'
                options={f'{name} [ID ${value:04X}]':value for value,name in known.items()}
            if schema(c)=='remove_area_restriction':
                options={f'Area {value}':value for value in range(1,7)}
                old=self.model.values(index)[i]
                if old not in options.values():options[f'Existing inactive index {old}']=old
            if schema(c) in FACTION_AI_COMMANDS and i==1:
                options={f'AI {value}':value for value in range(256)}
            if schema(c)=='open_village':
                from event_commands import village_options
                known=village_options(self.rom,self.model.entry['chapter'])
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown village'
                options={f'{name} [ID {value}]':value for value,name in known.items()}
            if schema(c) in ('talk_unmarried','child_talk_target'):
                from event_commands import unmarried_options
                known=unmarried_options(self.rom,i)
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown character'
                options={f'{name} [ID ${value:02X}]':value for value,name in known.items()}
            if schema(c)=='location_takeover' and i==1:
                from event_commands import castle_context
                known=castle_context(self.rom,self.model.entry['chapter'])[0]
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown location'
                options={f'{name} [ID {value}]':value for value,name in known.items()}
            if (schema(c)=='change_unit_faction' and i==1) or (schema(c)=='location_takeover' and i==0) or (schema(c) in FACTION_AI_COMMANDS and i==0):
                known={slot:'Player' if slot==0 else f'Faction slot {slot}' for slot in range(7)}
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown faction slot'
                options={f'{name} [ID {value}]':value for value,name in known.items()}
            if schema(c) in FACTION_GROUP_COMMANDS or (schema(c)=='set_faction_hostility' and i>0):
                known={slot:'Player' if slot==0 else f'Slot {slot}' for slot in range(7)} if i==0 or schema(c)=='set_faction_hostility' else faction_groups()
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown value'
                options={f'{name} [${value:02X}]':value for value,name in known.items()}
            if schema(c)=='add_unit_stat' and i<2:
                from event_commands import stat_recipients,UNIT_STATS
                known=dict(stat_recipients(self.rom) if i==0 else UNIT_STATS)
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown value'
                options={f'{name} (${value:02X})':value for value,name in known.items()}
            if schema(c)=='modify_love_points' and i<2:
                from event_commands import undeploy_options,give_recipients
                known=undeploy_options(self.rom) if i==0 else give_recipients(self.rom)
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown character'
                options={f'{name} [ID ${value:04X}]':value for value,name in known.items()}
            if schema(c) in ITEM_GRANT_COMMANDS or (schema(c) in ('add_unit_money','subtract_unit_money','change_unit_faction','send_inventory_supply') and i==0):
                from event_commands import give_recipients,player_item_options
                known=give_recipients(self.rom) if i==0 else player_item_options(self.rom)
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown value (preserve only)'
                options={f'{name} [ID ${value:04X}]' if i==0 else f'{name} [PID ${value:02X} / {value}]':value for value,name in known.items()}
            if c['opcode']==0x3b and i==1:
                from event_commands import TRANSITION_MODES
                known=dict(TRANSITION_MODES);old=self.model.values(index)[i]
                if old not in known:known[old]='Existing combined mode (preserve only)'
                options={name:value for value,name in known.items()}
            if schema(c) in ('set_permanent_flag',0x07) or (schema(c)=='deploy_group_child' and i==1):
                from event_commands import permanent_flag_options
                known=permanent_flag_options(self.rom);old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unnamed flag (preserve only)'
                options={f'{name} [ID {value} / ${value:02X}]':value for value,name in known.items()}
            if schema(c)=='remove_chapter_struct':
                from events import CHAPTERS
                known=dict(enumerate(CHAPTERS));old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unsupported chapter (preserve only)'
                options={f'{name} [ID {value}]':value for value,name in known.items()}
            if schema(c)=='set_unit_castle' or (schema(c)=='set_unit_position' and i<2):
                from event_commands import undeploy_options,castle_context
                known=undeploy_options(self.rom) if i==0 else castle_context(self.rom,self.model.entry['chapter'])[0]
                if schema(c)=='set_unit_position' and i==1:known={255:'Map position (use X/Y)',**known}
                old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown value (preserve only)'
                options={f'{name} [ID {value}]':value for value,name in known.items()}
            if (scripted and i in (0,3)) or schema(c) in ('undeploy_unit','remove_unit','replace_unit','asm_hide_unit','asm_appearance') or (schema(c)=='deploy_group_child' and i in (2,3)):
                from event_commands import undeploy_options
                known=undeploy_options(self.rom);old=self.model.values(index)[i]
                if old not in known:known[old]='Existing unknown character (preserve only)'
                options={f'{name} (${value:04X})':value for value,name in known.items()}
            if c['opcode'] in (0x08,0x4b,0x4c):
                from event_commands import chapter_flag_options
                from events import CHAPTERS
                chapter=number(self.drafts[index][0])
                known=dict(enumerate(CHAPTERS)) if i==0 else chapter_flag_options(chapter,self.rom)
                old=number(self.drafts[index][i])
                if old not in known:known[old]='Existing unsupported value (preserve only)'
                options={f'{name} [ID {value}]':value for value,name in known.items()}
            if (c['opcode'] in (0x23,0x28) and i in (0,1)) or schema(c) in ('deploy_group','register_group_sprites') or (schema(c)=='deploy_group_child' and i==0):
                if i==0:known=unit_groups(self.rom)
                else:
                    group=number(self.drafts[index][0]);known={k:v['label'] for k,v in group_units(self.rom,group).items()}
                old=number(self.drafts[index][i])
                if old not in known:known[old]=f'Existing unknown value {old}'
                options={name+f' [ID {value}]':value for value,name in known.items()}
            if c['opcode']==0x42:
                known=dict(self.names) if i==0 else {0:'Slot 1',1:'Slot 2'}
                old=self.model.values(index)[i]
                if old not in known:known[old]=f'Existing value ${old:X}'
                options={f'{name} (${value:04X})':value for value,name in known.items()} if i==0 else {name:value for value,name in known.items()}
            if c['opcode']==0x44:
                if i==0:
                    known=deployment_options(self.rom,1,self.model.entry['chapter'])
                elif i==1:
                    known={255:'Any AI',**{value:f'AI {value}' for value in range(255)}}
                else:
                    from event_commands import undeploy_options
                    known={65535:'Any character',**undeploy_options(self.rom)}
                old=self.model.values(index)[i]
                if old not in known:
                    known[old]='Existing value (preserve only)'
                options={f'{name} [ID {value}]':value for value,name in known.items()}
            if c['opcode']==0x43 and i==2:
                options={'Slot 1':0,'Slot 2':1}
            if schema(c)=='talk_target':
                known=talk_options(self.rom,i);old=self.model.values(index)[i]
                if old not in known:known[old]=f'Existing unknown character ${old:02X}'
                options={f'{name} (${value:02X})':value for value,name in known.items()}
            if c['opcode'] in (0x22,0x24,0x25,0x27):
                from event_commands import temporary_options,coordinate_move_options
                known=coordinate_move_options(self.rom,i) if c['opcode'] in (0x22,0x25) else temporary_options(self.rom,i) if c['opcode']==0x27 else deployment_options(self.rom,i,self.model.entry['chapter'])
                if known:
                    current_value=self.model.values(index)[i]
                    if current_value not in known:known[current_value]=f'Existing unknown {current_value}'
                    options={f'{name} ({value})':value for value,name in known.items()}
            if audio_kind(c):
                known=audio_options(c)
                current_value=self.model.values(index)[i]
                if current_value not in known:known[current_value]=f'Existing unknown ${current_value:04X}'
                options={f'{name} (0x{value:04X})':value for value,name in known.items()}
            if c['opcode']==0x0d and i<2:
                known=CASTLE_NAMES if i==0 else CASTLE_NAME_COLORS
                options={name:value for value,name in sorted(known.items(),key=lambda item:item[1])}
                old=self.model.values(index)[i]
                if old not in known:options[f'Existing value (${old:0{size*2}X})']=old
            if c['opcode'] in (0x0c,0x14) and i==0:
                options={o['label']+f" (${o['pointer']:06X})":o['pointer'] for o in self.model.dialogues()}
                old=self.model.values(index)[i]
                if old not in options.values():options[f'Existing scene (${old:06X})']=old
            if c['opcode']==0x14 and i==1:
                known=dict(BACKGROUNDS);old=self.model.values(index)[i]
                if old not in known:known[old]=f'Existing unknown background {old}'
                options={f'{name} ({value})':value for value,name in known.items()}
            value=self.drafts[index][i]
            if options:value=next((label for label,key in options.items() if str(key)==value),value)
            var=tk.StringVar(value=value);self.variables.append(var);self.field_options.append(options)
            widget=ttk.Combobox(field_parent,state='readonly',textvariable=var,values=list(options),width=38) if options else ttk.Spinbox(field_parent,from_=low,to=high,textvariable=var,width=12)
            widget.grid(row=field_row,column=1,sticky='w')
            if c['opcode']==0x14 and i==1:
                ttk.Button(self.fields,text='Edit background…',command=self.open_background).grid(row=i,column=2,padx=6)
            if c['opcode'] in (0x0c,0x14) and i==0:
                widget.config(width=48)
                ttk.Button(self.fields,text='Find dialogue…',command=self.choose_dialogue).grid(row=i,column=2,padx=6)
            if c['opcode']==0x12:
                def explain_word(*_,v=var,choices=options):
                    from sound_words import describe_word
                    text=v.get()
                    try:value=choices[text] if text in choices else number(text)
                    except ValueError:self.help.set(HELP[0x12]);return
                    self.help.set(HELP[0x12]+'\n\n'+describe_word(value))
                var.trace_add('write',explain_word);explain_word()
        if schema(c)=='set_unit_position':
            def update_position_fields(*_):
                castle=self.field_options[1].get(self.variables[1].get())
                for row in (2,3):
                    self.fields.grid_slaves(row=row,column=1)[0].config(state='normal' if castle==255 else 'disabled')
            self.variables[1].trace_add('write',update_position_fields)
            update_position_fields()
        if c['opcode'] in (0x08,0x4b,0x4c):
            def update_flags(*_):
                from event_commands import chapter_flag_options
                chapter=self.field_options[0].get(self.variables[0].get())
                if chapter is None:return
                value=self.field_options[1].get(self.variables[1].get())
                if value is None:
                    try:value=number(self.variables[1].get())
                    except ValueError:return
                known=chapter_flag_options(chapter,self.rom)
                if value not in known:known[value]='Existing unsupported value (preserve only)'
                options={f'{name} [ID {key}]':key for key,name in known.items()}
                self.field_options[1]=options
                self.fields.grid_slaves(row=1,column=1)[0].config(values=list(options))
                self.variables[1].set(next(label for label,key in options.items() if key==value))
                self.remember_command()
            self.variables[0].trace_add('write',update_flags)
        if schema(c) in ITEM_GRANT_COMMANDS:
            from player_items import SlotLocations
            if not hasattr(self.model,'_item_locations'):
                try:self.model._item_locations=SlotLocations(self.rom)
                except (ValueError,IndexError):self.model._item_locations=None
            def explain_item_grant(*_):
                if self.command!=index:return
                text=self.variables[1].get();slot=self.field_options[1].get(text)
                if slot is None:return
                locations=self.model._item_locations
                if locations is None or slot not in locations.rows:
                    self.help.set(HELP[schema(c)]+'\n\nIndexed appearances unavailable for this slot.');return
                rows=locations.rows[slot]
                uses='\n'.join(row.title for row in rows) or 'No indexed appearances found; custom ASM or unindexed paths may still use it.'
                self.help.set(HELP[schema(c)]+f'\n\nSelected PID ${slot:02X} - indexed appearances:\n'+uses+'\n\n'+locations.summary(slot)+f'\nIndex coverage: {len(locations.warnings)} unresolved/partial paths. Review the source events before reusing a slot.')
            self.variables[1].trace_add('write',explain_item_grant);explain_item_grant()
        if c['opcode']==0x3b:
            def explain_transition(*_):
                if self.command!=index:return
                try:
                    timing=number(self.variables[0].get())
                    text=self.variables[1].get();mode=self.field_options[1].get(text)
                    if mode is None:mode=number(text)
                    if not 0<=timing<=63 or not 0<=mode<=3:raise ValueError()
                    packed=timing|(mode<<6)
                    warning='Existing zero timing is preserved; on a bright screen it can take about 64 seconds to fade out.' if timing==0 else f'Approximate fade-out time: {15*timing/60:.2f} seconds at 60 fps (setup time is additional).'
                    if mode&2:warning+=' Leave-dark mode needs a separate Fade In command before returning visible control.'
                    self.help.set(HELP[0x3b]+f'\n\nDraft parameter: ${packed:02X}. '+warning+'\nFinish temporary routes at End first; Halt alone is insufficient. Yield after dialogue and camera movement before transitioning. This editor does not insert waits or fade-in commands automatically.')
                except ValueError:self.help.set(HELP[0x3b]+'\n\nChoose a verified mode and a whole-number fade interval from 1 to 63; original zero can be retained.')
            for var in self.variables:var.trace_add('write',explain_transition)
            explain_transition()
        if schema(c)=='set_permanent_flag':
            def explain_permanent(*_):
                if self.command!=index:return
                from event_commands import permanent_flag_options
                text=self.variables[0].get();value=self.field_options[0].get(text)
                if value is None:return
                name=permanent_flag_options(self.rom).get(value,'Unnamed flag')
                self.help.set(HELP['set_permanent_flag']+f'\n\nSelected: {name} (ID {value}, ${value:02X}). This global flag will be set ON when this event executes. Changing the ROM command does not immediately change flags already stored in an existing save file.')
            self.variables[0].trace_add('write',explain_permanent);explain_permanent()
        if schema(c) in ('undeploy_unit','remove_unit','set_unit_castle'):
            import base64
            from portraits import character_portrait_id,Portrait,png_bytes
            from dialogue_characters import character_choices
            choices=character_choices(self.app)
            face=ttk.Label(self.fields);face.grid(row=len(FIELDS[schema(c)]),column=0,columnspan=2,sticky='w',pady=6)
            def preview_undeploy(*_):
                if self.command!=index:return
                face.config(image='',text='Portrait preview unavailable');face.photo=None
                try:
                    label=self.variables[0].get();identity=self.field_options[0].get(label)
                    if identity is None:identity=number(label)
                    class_id=choices.get(identity,('',None))[1]
                    portrait=Portrait(self.rom,character_portrait_id(self.rom,identity,class_id))
                    face.photo=tk.PhotoImage(master=self,data=base64.b64encode(png_bytes(portrait.rows,portrait.colors)))
                    face.config(image=face.photo,text='')
                except (ValueError,IndexError):pass
            self.variables[0].trace_add('write',preview_undeploy);preview_undeploy()
        if schema(c)=='deploy_group':
            def explain_group(*_):
                if self.command!=index:return
                try:
                    label=self.variables[0].get();group=self.field_options[0].get(label)
                    if group is None:group=number(label)
                    units=group_units(self.rom,group)
                    rows=[f"{u['label']}: destination ({u['x']}, {u['y']}), faction {u['faction']}, AI {u['ai']}, commander {'Yes' if u['leader'] else 'No'}, formation {u['formation']}" for u in units.values()]
                    self.help.set(HELP['deploy_group']+f'\n\nArmy group preview ({len(units)} records):\n'+'\n'.join(rows))
                except ValueError as error:self.help.set(HELP['deploy_group']+'\n\nPreview unavailable: '+str(error))
            self.variables[0].trace_add('write',explain_group);explain_group()
        if c['opcode'] in (0x22,0x25):
            if c['opcode']==0x22:
                flags=self.model.snapshot[c['offset']+7]
                ttk.Label(self.fields,text=f'Unknown high flag: {bool(flags & 128)} (read-only; preserved)').grid(row=9,column=0,columnspan=3,sticky='w',pady=6)
            def coordinate_source(*_):
                if self.command!=index:return
                mode=self.field_options[6].get(self.variables[6].get())
                for row in (1,2,3,4):
                    ignored=(mode in (1,3) and row in (1,2)) or (mode==2 and row in (3,4))
                    self.fields.grid_slaves(row=row,column=1)[0].config(state='disabled' if ignored else 'normal')
                self.help.set(HELP[c['opcode']]+'\n\n'+('Start coordinates come from Event Unit Slot 1.' if mode in (1,3) else 'Destination coordinates come from Event Unit Slot 2.' if mode==2 else 'Both start and destination use the explicit coordinate fields.'))
            self.variables[6].trace_add('write',coordinate_source);coordinate_source()
        if c['opcode']==0x3f:
            from camera_routes import camera_preview
            pointer=int.from_bytes(self.model.snapshot[c['offset']+1:c['offset']+4],'little')
            ttk.Button(self.fields,text='Edit camera route...',command=self.open_route).grid(row=1,column=0,columnspan=2,sticky='w',pady=8)
            self.help.set(HELP[0x3f]+'\n\n'+camera_preview(self.rom,pointer))
        if c['opcode']==0x27:
            from movement_routes import route_preview
            raw_command=self.model.snapshot[c['offset']:c['offset']+c['size']]
            pointer=int.from_bytes(raw_command[7:10],'little')
            ttk.Button(self.fields,text='Edit movement route...',command=self.open_route).grid(row=6,column=0,columnspan=2,sticky='w',pady=8)
            self.help.set(HELP[0x27]+'\n\n'+route_preview(self.rom,pointer))
        if c['opcode'] in (0x23,0x28):
            self.configure_group_load(index,c)
        if c['opcode']==0x14:
            mode=self.model.snapshot[c['offset']+5]
            ttk.Label(self.fields,text=f'Dialogue Type: {mode} (read-only; preserved)').grid(row=3,column=0,columnspan=3,sticky='w',pady=6)
        raw=self.model.snapshot[c['offset']:c['offset']+c['size']]
        self.raw.set('Loaded command bytes (read-only):\n'+hex_dump(raw,self.model.profile['start']+c['offset']))
        if self._parameter_reset is not None:self.after_cancel(self._parameter_reset)
        self._parameter_reset=self.after_idle(self.reset_parameter_view)
    def configure_group_load(self,index,command):
        opcode=command['opcode']
        def value(i):
            text=self.variables[i].get()
            return self.field_options[i][text] if text in self.field_options[i] else number(text)
        def explain(*_):
            if self.command!=index:return
            try:unit=group_units(self.rom,value(0))[value(1)]
            except (ValueError,KeyError):self.help.set(HELP[opcode]+'\n\nChoose an existing entry in the selected group.');return
            color_note=''
            if opcode==0x23:
                color=self.model.snapshot[command['offset']+7]
                color_note=f' Stored sprite color: {color} (preserved).'
            self.help.set(HELP[opcode]+f"\n\nArmy record (read-only here): {unit['label']}; destination ({unit['x']}, {unit['y']}); faction slot {unit['faction']}; AI {unit['ai']}; commander {'Yes' if unit['leader'] else 'No'}; formation {unit['formation']}.{color_note}")
        def group_changed(*_):
            if self.command!=index:return
            try:previous=value(1)
            except ValueError:previous=None
            try:units=group_units(self.rom,value(0))
            except ValueError:return
            options={u['label']+f' [ID {k}]':k for k,u in units.items()}
            self.field_options[1]=options
            widget=self.fields.grid_slaves(row=1,column=1)[0];widget.config(values=list(options))
            self.variables[1].set(next((k for k,v in options.items() if v==previous),next(iter(options),'')))
            explain()
        self.variables[0].trace_add('write',group_changed);self.variables[1].trace_add('write',explain);explain()

    def clear_parameter_fields(self):
        # An empty grid frame can retain the previous command's requested height.
        # Recreate it, and only display it when the selected command has operands.
        self.fields.destroy();self.fields=ttk.Frame(self.parameters)
    def wrap_parameter_help(self,event):
        width=max(120,event.width-16)
        self.help_label.config(wraplength=width);self.raw_label.config(wraplength=width)
    def reset_parameter_view(self):
        self._parameter_reset=None
        if not self.winfo_exists():return
        self.update_idletasks()
        self.parameter_canvas.configure(scrollregion=self.parameter_canvas.bbox('all'))
        self.parameter_canvas.yview_moveto(0)

    def open_background(self):
        if self.model is None or self.command is None or self.model.commands[self.command]['opcode']!=0x14:return
        self.remember_command()
        try:index=number(self.drafts[self.command][1])
        except ValueError:return
        window=self.app.edit_background(index)
        if window:
            window.transient(self)
            window.bind('<Destroy>',lambda event:self.grab_set() if event.widget is window and self.winfo_exists() else None,add='+')

    def choose_dialogue(self):
        if self.model is None or self.command is None:return
        choices=self.model.dialogues()
        if not choices:messagebox.showinfo('Dialogue unavailable','No supported dialogue scenes are available for this ROM profile.',parent=self);return
        from dialogue_picker import DialoguePicker
        def chosen(scene):
            value=scene['pointer'];label=next(k for k,v in self.field_options[0].items() if v==value)
            self.variables[0].set(label);self.remember_command()
        DialoguePicker(self,choices,chosen)

    def open_dialogue(self):
        if self.model is None or self.command is None:return
        node=self.model.commands[self.command]
        if node.get('shared_scene') or 'growth' in self.model.entry:return
        if not self.settle():return
        # Discard also restores the loaded pointer before opening its text.
        self.load(self.current)
        if not self.model:return
        command=next((i for i,c in enumerate(self.model.commands) if c['offset']==node['offset'] and c['opcode']==node['opcode']),None)
        if command is None:return
        from dialogue import check_profile
        try:check_profile(self.rom)
        except ValueError as error:messagebox.showerror('Unsupported dialogue layout',str(error),parent=self);return
        entry=dict(address=self.model.profile['start']+node['offset']+1,group=CHAPTERS[self.model.entry['chapter']],label=self.model.entry['label']+f' / command {command+1}',section='Events')
        from dialogue_window import DialogueWindow
        window=DialogueWindow(self.app,entry);window.transient(self)
        def closed(event):
            if event.widget is window and self.winfo_exists():
                self.load(self.current);self.commands.selection_set(str(command));self.select_command();self.grab_set()
        window.bind('<Destroy>',closed,add='+')

    def inspect_ai(self):
        if self.model is None or self.command is None or self.model.commands[self.command]['opcode']!=0x24:return
        self.remember_command()
        try:faction=number(self.drafts[self.command][1]);group=number(self.drafts[self.command][9])
        except ValueError:messagebox.showerror('Invalid AI selection','Choose a valid faction and AI group first.',parent=self);return
        window=self.app.view_ai(self.model.entry['chapter'],faction,group)
        if window:
            window.transient(self)
            window.bind('<Destroy>',lambda event:self.grab_set() if event.widget is window and self.winfo_exists() else None,add='+')

    def preview_audio(self):
        if self.model is None or self.command is None:return
        c=self.model.commands[self.command];kind={0x0e:'music',0x11:'byte',0x12:'word'}.get(c['opcode'])
        if kind is None:return
        self.remember_command()
        try:value=number(self.drafts[self.command][0])
        except ValueError:messagebox.showerror('Invalid audio selection','Choose a named music/effect option before previewing.',parent=self);return
        self.app.open_audio(kind,value,autoplay=True)

    def open_scripted_battle(self):
        if not self.settle():return
        if self.pending():self.load(self.current)
        return self.app.edit_scripted_battle(self)

    def open_route(self):
        if self.model is None or self.command is None:return
        command=self.command
        if self.model.commands[command]['opcode'] not in (0x27,0x3f):return
        offset=self.model.commands[command]['offset']
        if not self.settle():return
        if self.pending():self.load(self.current)
        if self.model is None:return
        command=next((i for i,c in enumerate(self.model.commands) if c['offset']==offset and c['opcode'] in (0x27,0x3f)),None)
        if command is None:return
        from route_window import RouteWindow
        try:RouteWindow(self,self.current,command,camera=self.model.commands[command]['opcode']==0x3f)
        except ValueError as error:messagebox.showerror('Route unavailable',str(error),parent=self)

    def save(self):
        if self.model is None:return False
        if self.app.rom is not self.rom:messagebox.showerror('ROM changed','Reopen Event Editor for the current ROM.',parent=self);return False
        if not self.pending():self.status.set('No pending command edits.');return True
        before=bytes(self.rom.data)
        try:
            updates={}
            for i,values in self.drafts.items():
                updates[i]=[]
                for value,field in zip(values,FIELDS[schema(self.model.commands[i])]):
                    try:updates[i].append(number(value.strip()))
                    except ValueError:raise ValueError(f'Command {i+1}: {field[0]} needs a decimal number or 0x hexadecimal value.')
            if self.structure.dirty:
                warning='Write the new command order? Changes affect all callers of this block. Test the sequence in game.'
                old=self.structure.base.profile['start']
                new=self.model.profile['start']
                if old!=new:
                    warning=(f"Relocate event ${self.model.entry['id']:03X} from PC ${old:06X} to ${new:06X}?\n"
                             f"{len(self.structure.base.snapshot)} → {len(self.model.snapshot)} bytes. ROM size stays unchanged.\n\n"
                             "Only this event ID will point to the new copy. Other IDs retain the old data. "
                             "Linked tools that require the original layout may become read-only or still show the original records. "
                             "Use the Event Editor for the relocated commands. Test playback and skipping in game.")
                if self.structure.waits:
                    warning+=f'\n\n{self.structure.waits} bytes cannot fit a safe jump. Each will become a Yield and may add one frame or affect input timing. Cancel to fill that space yourself.'
                if not messagebox.askyesno('Write event structure',warning,parent=self):return False
            details=self.structure.write(updates)
            if details:self.rom.save_original('Event commands: '+self.model.entry['label'],details)
        except (ValueError,OSError,OverflowError) as error:
            self.rom.data[:]=before;messagebox.showerror('Cannot save event commands',str(error),parent=self);return False
        self.app.refresh_after_history();self.refresh_entries();self.populate();self.load(self.current);self.status.set('Saved to the original ROM with automatic backup and undo history.');return True
    def reload(self):
        if self.pending() and not messagebox.askyesno('Reload script','Discard the current command draft?',parent=self):return
        self.load(self.current)
    def history(self,redo):
        if not self.settle():return
        try:self.rom.redo() if redo else self.rom.undo()
        except (ValueError,OSError) as error:messagebox.showerror('History unavailable',str(error),parent=self);return
        self.app.refresh_after_history()
        index=self.current
        self.current=None
        self.refresh_entries()
        if index is None or index>=len(self.entries):
            index=next(i for i,e in enumerate(self.entries) if e['chapter']==self.chapter.current())
        self.focus_event(self.entries[index]['id'])
    def launch(self):return self.app.save_and_launch(save_callback=self.save,parent=self)
    def open_linked(self,kind):
        if self.current is None or not self.settle():return
        if self.pending():self.load(self.current)
        entry=self.entries[self.current]
        if 'custom' in entry:
            self.status.set('This event uses Edit trigger. Native event links do not apply.')
            return
        if kind=='villages':
            window=self.app.edit_villages();rows=__import__('villages').entries();key='event_id'
        else:
            module=__import__(kind);rows=module.catalogue()['entries'];key='id' if kind=='reinforcements' else 'events'
            window=getattr(self.app,'edit_'+kind)()
        if window:
            window.transient(self);window.chapter.current(entry['chapter']);window.populate()
            index=next((i for i,e in enumerate(rows) if (e.get(key)==entry['id'] if key!='events' else entry['id'] in e.get(key,[]))),None)
            if index is not None and index in window.visible:
                window.load(index);window.list.selection_clear(0,'end');window.list.selection_set(window.visible.index(index));window.list.see(window.visible.index(index))
            window.bind('<Destroy>',lambda event:self.grab_set() if event.widget is window and self.winfo_exists() else None,add='+')
    def destroy(self):
        if self._parameter_reset is not None:
            self.after_cancel(self._parameter_reset);self._parameter_reset=None
        super().destroy()
    def close(self):
        if self.settle():self.destroy()

def event_size_summary(model):
    start=model.profile['start']
    total=len(model.snapshot)
    used=sum(c['size'] for c in model.commands)
    if 'custom' in model.entry:
        return (f'Total event Block size {total:,} B  |  PC {start:06X}\n'
                f'Commands {used} B  |  Free {total-used} B\n'+model.entry['source'])
    original=sum(c['size'] for c in model.entry['commands'])
    free=original-used
    lines=[f'Total event Block size {total:,} B  ·  PC ${start:06X}–${start+total-1:06X}',
           f'Commands {used:,} B  ·  Other data {total-original:,} B'+(f'  ·  Unused total {free:,} B' if free else '')]
    entries=catalogue()['entries']
    shared=[f"${e['id']:03X}" for e in entries if e['profile']['start']==start and e['id']!=model.entry['id']]
    adjacent=any(e['profile']['start']==start+total for e in entries)
    if 'growth' in model.entry:
        lines.append('Private event block · Overflow uses new ROM space.')
        return '\n'.join(lines)
    lines.append('In-place growth: 0 B · Another event follows immediately.' if adjacent else
                 'In-place growth unknown · No verified free space follows this block.')
    if shared:
        lines.append('Shared block · Changes also affect '+', '.join(shared))
    return '\n'.join(lines)

def open_event_command_window(app,event_id=None):
    if not app.rom:messagebox.showinfo('Open a ROM','Open a FE4 ROM first.',parent=app);return
    if app.settle():return EventCommandWindow(app,event_id)

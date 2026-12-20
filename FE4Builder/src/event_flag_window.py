"""Browse chapter and global flag uses without editing ROM bytes."""
import tkinter as tk
from tkinter import ttk,messagebox
from event_flags import GLOBAL,SCOPES,labels,path_for,rename,scan,suggested
from event_commands import chapter_flag_options,permanent_flag_options,schema


class FlagManager(tk.Toplevel):
    def __init__(self,app,editor=None):
        super().__init__(editor or app)
        self.app,self.editor,self.rom=app,editor,app.rom
        self.title('Event Flag Manager')
        self.geometry('1060x650')
        self.minsize(820,520)
        self.transient(editor or app)
        self.grab_set()
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.bind('<Escape>',lambda _:self.close())
        self.uses,self.skipped=scan(self.rom)
        body=ttk.Frame(self,padding=14)
        body.pack(fill='both',expand=True)
        top=ttk.Frame(body)
        top.pack(fill='x')
        ttk.Label(top,text='Event Flag Manager',style='Title.TLabel').pack(side='left')
        self.scope=ttk.Combobox(top,state='readonly',values=SCOPES,width=20)
        self.scope.pack(side='left',padx=12)
        self.scope.current(editor.chapter.current() if editor else 0)
        self.scope.bind('<<ComboboxSelected>>',lambda _:self.refresh())
        self.find=tk.StringVar()
        ttk.Entry(top,textvariable=self.find,width=22).pack(side='right')
        ttk.Label(top,text='Search ID, name or use').pack(side='right',padx=6)
        self.find.trace_add('write',lambda *_:self.refresh())
        ttk.Button(top,text='Rescan',command=self.rescan).pack(side='left')
        self.summary=ttk.Label(body)
        self.summary.pack(anchor='w',pady=8)
        area=ttk.Panedwindow(body,orient='horizontal')
        area.pack(fill='both',expand=True)
        left=ttk.Frame(area)
        right=ttk.Frame(area,padding=(12,0,0,0))
        area.add(left,weight=1)
        area.add(right,weight=1)
        self.flags=self.table(left,[('ID',48),('Flag',206),('Live',52),('Status',110)])
        self.flags.bind('<<TreeviewSelect>>',self.select)
        self.title_text=ttk.Label(right,font='TkHeadingFont',wraplength=410)
        self.title_text.pack(anchor='w')
        ttk.Label(right,text='Custom name · Leave blank to restore the default').pack(anchor='w',pady=(10,2))
        line=ttk.Frame(right)
        line.pack(fill='x')
        self.name=ttk.Entry(line)
        self.name.pack(side='left',fill='x',expand=True)
        self.name.bind('<Return>',self.save)
        ttk.Button(line,text='Save name',command=self.save).pack(side='right',padx=4)
        self.note=ttk.Label(right,text='',wraplength=420)
        self.note.pack(anchor='w',pady=6)
        ttk.Label(right,text='Uses in saved events and original chapter references',font='TkHeadingFont').pack(anchor='w',pady=4)
        self.open_button=ttk.Button(right,text='Open in Event Editor',state='disabled',command=self.open_use)
        self.open_button.pack(side='bottom',anchor='e',pady=6)
        self.links=self.table(right,[('Action',105),('Event or reference',430)])
        self.links.bind('<Double-1>',self.open_use)
        self.links.bind('<<TreeviewSelect>>',self.link_selected)
        ttk.Label(body,text='Reference rows describe the original chapter. Unlisted uses in game code or modified triggers are possible. Suggestions are provisional.',wraplength=790).pack(anchor='w',pady=(8,2))
        ttk.Label(body,text='Names are saved separately in '+path_for(self.rom).name).pack(anchor='w')
        selected=None
        if editor and editor.model and editor.command is not None:
            editor.remember_command()
            kind=schema(editor.model.commands[editor.command])
            values=editor.drafts.get(editor.command)
            if values and kind in (8,75,76):
                self.scope.current(int(values[0]))
                selected=int(values[1])
            elif values and kind in (7,'set_permanent_flag','deploy_group_child'):
                self.scope.current(GLOBAL)
                selected=int(values[1 if kind=='deploy_group_child' else 0])
        self.refresh(selected)
        if getattr(self.rom,'flag_error',None):
            messagebox.showwarning('Cannot read flag names',self.rom.flag_error,parent=self)

    def table(self,parent,columns):
        frame=ttk.Frame(parent)
        frame.pack(fill='both',expand=True)
        frame.columnconfigure(0,weight=1)
        frame.rowconfigure(0,weight=1)
        tree=ttk.Treeview(frame,columns=[c for c,w in columns],show='headings',selectmode='browse')
        for i,(key,width) in enumerate(columns):
            tree.heading(key,text=key,anchor='w')
            tree.column(key,width=width,minwidth=width,stretch=i==1)
        tree.grid(row=0,column=0,sticky='nsew')
        for axis in 'xy':
            bar=ttk.Scrollbar(frame,orient='horizontal' if axis=='x' else 'vertical',command=getattr(tree,axis+'view'))
            tree.configure(**{axis+'scrollcommand':bar.set})
            bar.grid(row=int(axis=='x'),column=int(axis=='y'),sticky='ew' if axis=='x' else 'ns')
        return tree

    def rescan(self):
        if self.app.rom is not self.rom:return
        self.uses,self.skipped=scan(self.rom)
        selected=self.flags.selection()
        self.refresh(selected[0] if selected else None)

    def refresh(self,selected=None):
        scope=self.scope.current()
        self.defaults=permanent_flag_options() if scope==GLOBAL else chapter_flag_options(scope)
        if scope==GLOBAL:
            for s,i in self.uses:
                if s==GLOBAL:self.defaults.setdefault(i,'Existing unnamed flag')
        self.flags.delete(*self.flags.get_children())
        query=self.find.get().strip().casefold()
        candidate=None if scope==GLOBAL or self.skipped else suggested(self.rom,scope,self.uses)
        for i,default in sorted(self.defaults.items()):
            custom=labels(self.rom).get(f'{scope}:{i}')
            rows=self.uses.get((scope,i),[])
            live=sum(row[0]!='Reference' for row in rows)
            status='Custom' if custom else 'Used' if live else 'Reference' if rows or default!='Unnamed flag' else 'No hits'
            if i==candidate:status='Suggested'
            if query not in f'{i} ${i:02X} {default} {custom or ""} {status} {" ".join(r[1] for r in rows)}'.casefold():continue
            self.flags.insert('','end',iid=str(i),values=(i,custom or default,live,status))
        ids=self.flags.get_children()
        info=f'{len(ids)} flags shown'
        if candidate is not None:info+=f'   ·   Suggested unused flag {candidate}'
        if self.skipped:info+=f'   ·   Incomplete scan, {len(self.skipped)} unsupported scripts or tables'
        self.summary.config(text=info)
        if ids:
            key=str(selected) if str(selected) in ids else ids[0]
            self.flags.selection_set(key)
            self.flags.see(key)
        self.select()

    def select(self,*_):
        self.links.delete(*self.links.get_children())
        self.open_button.config(state='disabled')
        self.name.delete(0,'end')
        self.note.config(text='')
        self.title_text.config(text='No matching flags')
        if not self.flags.selection():return
        i=int(self.flags.selection()[0])
        scope=self.scope.current()
        self.title_text.config(text=f'Flag {i} (${i:02X}) · {self.defaults[i]}')
        self.name.insert(0,labels(self.rom).get(f'{scope}:{i}',''))
        self.rows=self.uses.get((scope,i),[])
        for n,row in enumerate(self.rows):
            self.links.insert('','end',iid=str(n),values=row[:2])
        if not self.rows:self.note.config(text='No indexed uses found.')

    def save(self,*_):
        if not self.flags.selection():return
        i=int(self.flags.selection()[0])
        try:rename(self.rom,self.scope.current(),i,self.name.get())
        except (OSError,ValueError) as error:
            messagebox.showerror('Cannot save name',str(error),parent=self)
            return
        from event_command_window import EventCommandWindow
        windows=set(getattr(self.app,'editor_windows',()))
        if self.editor:windows.add(self.editor)
        for w in windows:
            if not isinstance(w,EventCommandWindow) or w.rom is not self.rom or not w.model:continue
            w.remember_command()
            w.refresh_entries()
            if w.current>=len(w.entries):continue
            w.populate()
            if 'custom' in w.model.entry:
                w.model.entry=dict(w.model.entry,source=w.entries[w.current]['source'])
            w.render_commands(w.command or 0)
            w.show_reference(w.current)
        self.refresh(i)
        self.summary.config(text='Saved. ROM bytes are unchanged.')

    def link_selected(self,*_):
        sel=self.links.selection()
        self.open_button.config(state='normal' if sel and self.rows[int(sel[0])][2] is not None else 'disabled')

    def open_use(self,*_):
        if not self.links.selection():return
        _,_,eid,n=self.rows[int(self.links.selection()[0])]
        if eid is None:return
        self.close()
        w=self.editor or self.app.edit_events(eid)
        if not w or not w.focus_event(eid):return
        w.tabs.select(0)
        if n is not None and w.commands.exists(str(n)):
            w.commands.selection_set(str(n))
            w.commands.see(str(n))
            w.select_command()

    def close(self):
        self.destroy()
        w=self.editor
        if w:
            w.grab_set()

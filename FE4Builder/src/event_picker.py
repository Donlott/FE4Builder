"""Searchable command template picker for the fixed-size Event Editor."""
import tkinter as tk
from tkinter import ttk
from event_commands import HELP,schema
from event_structure import templates,sample,branch_row,BRANCHES


def command_name(command):
    if command.get('pair'):return 'If / Else (two branches)'
    if command['opcode'] in BRANCHES:return BRANCHES[command['opcode']]
    text=command['name'].split(' / ')[-1].replace('_',' ').title()
    return text.replace('Sfx','SFX').replace('Ai ','AI ').replace('Unitgroup','Unit Group').replace('Form Map','From Map')


class CommandPicker(tk.Toplevel):
    def __init__(self,parent,free):
        super().__init__(parent)
        self.parent=parent
        self.free=free
        self.title('Insert command')
        self.geometry('780x570')
        self.minsize(580,440)
        self.transient(parent)
        self.grab_set()
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.bind('<Escape>',lambda _:self.close())
        frame=ttk.Frame(self,padding=12)
        frame.pack(fill='both',expand=True)
        ttk.Label(frame,text=f'Insert before selection   ·   {free} B available in this section',font='TkHeadingFont').pack(anchor='w')
        ttk.Label(frame,text='Search by command, category or description').pack(anchor='w',pady=(8,2))
        self.query=tk.StringVar()
        search=ttk.Entry(frame,textvariable=self.query)
        search.pack(fill='x')
        search.bind('<Return>',lambda _:self.insert())
        buttons=ttk.Frame(frame)
        buttons.pack(side='bottom',fill='x',pady=(8,0))
        self.accept=ttk.Button(buttons,text='Insert command',command=self.insert,state='disabled')
        self.accept.pack(side='right')
        ttk.Button(buttons,text='Cancel',command=self.close).pack(side='right',padx=6)
        self.note=tk.StringVar()
        ttk.Label(buttons,textvariable=self.note,wraplength=320).pack(side='left')
        self.detail=tk.Text(frame,height=6,wrap='word',state='disabled',font='TkDefaultFont')
        self.detail.pack(side='bottom',fill='x',pady=(6,0))
        box=ttk.Frame(frame)
        box.pack(fill='both',expand=True,pady=(8,0))
        self.tree=ttk.Treeview(box,columns=('bytes',),selectmode='browse')
        self.tree.heading('#0',text='Category / command',anchor='w')
        self.tree.column('bytes',width=90,stretch=False,anchor='center')
        self.tree.heading('bytes',text='Bytes')
        bar=ttk.Scrollbar(box,command=self.tree.yview)
        bar.pack(side='right',fill='y')
        self.tree.configure(yscrollcommand=bar.set)
        self.tree.pack(fill='both',expand=True)
        self.tree.bind('<<TreeviewSelect>>',self.preview)
        self.tree.bind('<Double-1>',lambda e:self.insert() if self.tree.identify_row(e.y) in self.rows else None)
        self.tree.bind('<Return>',lambda _:self.insert())
        self.query.trace_add('write',self.populate)
        self.cache={}
        self.populate()
        search.focus_set()

    def populate(self,*_):
        self.tree.delete(*self.tree.get_children())
        self.rows={}
        terms=self.query.get().lower().split()
        choices=[*templates().values(),*(branch_row(op) for op in BRANCHES),
                 dict(branch_row(4),pair=True,size=6)]
        for category,image in self.parent.badges.items():
            group=None
            for c in sorted(choices,key=command_name):
                key=schema(c)
                if self.parent.categories[key]!=category:continue
                text=(command_name(c)+' '+category+' '+c['name']+' '+HELP[key]).lower()
                if not all(term in text for term in terms):continue
                if group is None:
                    group=self.tree.insert('','end',text='  '+category,image=image,open=True)
                row=self.tree.insert(group,'end',text=command_name(c),values=(c['size'],))
                self.rows[row]=c
        self.choice=None
        if self.rows:
            first=next(iter(self.rows))
            self.tree.selection_set(first)
            self.tree.focus(first)
        self.preview()

    def preview(self,*_):
        selection=self.tree.selection()
        c=self.rows.get(selection[0]) if selection else None
        self.choice=None
        info='Choose a command.' if self.rows else 'No commands match this filter.'
        note='Only supported inline commands are listed.'
        if c:
            key=schema(c)
            info=HELP[key]
            if key in BRANCHES:
                self.choice=c
                self.note.set('Choose destinations in the next window.')
                self.detail.configure(state='normal')
                self.detail.delete('1.0','end')
                self.detail.insert('1.0',info+'\n\nSelect the first command after a check before inserting. New destinations must be forward in this event.')
                self.detail.configure(state='disabled')
                self.accept.configure(state='normal')
                return
            try:
                if key not in self.cache:
                    self.cache[key]=sample(self.parent.rom,key,self.parent.model.entry['chapter'])
                example=self.cache[key]
                info=f"Copies parameters from {example[2]}. Review them after inserting.\n\n"+info
                if c['size']<=self.free:
                    self.choice=example
                    note=f"{self.free-c['size']} B remaining after insertion."
                elif 'custom' in self.parent.model.entry:
                    note=f'Needs {c["size"]-self.free} more bytes. Custom events cannot grow beyond 1,024 bytes.'
                else:
                    self.choice=example
                    note=f"Needs {c['size']-self.free} extra B. Relocation required on save."
            except ValueError as error:
                note=str(error)
        self.note.set(note)
        self.accept.configure(state='normal' if self.choice else 'disabled')
        self.detail.configure(state='normal')
        self.detail.delete('1.0','end')
        self.detail.insert('1.0',info)
        self.detail.configure(state='disabled')

    def insert(self):
        self.preview()
        if self.choice:
            self.close()
            if isinstance(self.choice,dict):
                return BranchPicker(self.parent,self.choice['opcode'],self.choice.get('pair',False))
            self.parent.edit_structure('insert',self.choice)

    def close(self):
        self.destroy()
        self.parent.grab_set()


class BranchPicker(tk.Toplevel):
    """Choose destinations from the pre-insertion command list."""
    def __init__(self,parent,op,pair=False,redirect=False):
        super().__init__(parent)
        self.parent=parent
        self.index=parent.command
        self.op,self.pair,self.redirect=op,pair,redirect
        self.title('If / Else' if pair else BRANCHES[op]+' — destination')
        self.transient(parent)
        self.grab_set()
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.bind('<Escape>',lambda _:self.close())
        body=ttk.Frame(self,padding=16)
        body.pack(fill='both',expand=True)
        self.rows=[f'#{i+1}  '+str(parent.commands.item(str(i),'values')[2])[:96]
                   for i in range(len(parent.model.commands))]
        self.status=ttk.Label(body,wraplength=530)
        self.status.pack(side='bottom',anchor='w',pady=5)
        hint=('Build both blocks first. The selected row starts the true block. If the last check is false, skip to Else. The true block jumps over Else to the continuation.'
              if pair else HELP[op])
        if op!=2:
            hint+='\nPrevious row: '+(self.rows[self.index-1] if self.index else 'None. Add a check first to supply the result.')
        ttk.Label(body,text=hint,wraplength=520,justify='left').pack(anchor='w')
        ttk.Label(body,text=('True block starts at ' if pair else 'Selected row ')+self.rows[self.index],
                  wraplength=520,font='TkHeadingFont').pack(anchor='w',pady=8)
        self.start=self.index+int(pair or redirect)
        self.target=self.field(body,'Else starts at' if pair else 'Destination')
        self.target.configure(values=self.rows[self.start:len(self.rows)-int(pair)])
        if self.target.cget('values'):
            dest=parent.structure.links().get(self.index,-1) if redirect else -1
            initial=dest-self.start if dest>=self.start else min(int(not pair and not redirect),len(self.target.cget('values'))-1)
            self.target.current(initial)
        if pair:
            self.after_row=self.field(body,'Continue after Else at')
            self.target.bind('<<ComboboxSelected>>',self.continuations)
            self.continuations()
        buttons=ttk.Frame(body)
        buttons.pack(fill='x',pady=8)
        ttk.Button(buttons,text='Cancel',command=self.close).pack(side='left')
        self.apply_button=ttk.Button(buttons,text='Change destination' if redirect else 'Insert branches' if pair else 'Insert branch',command=self.apply)
        self.apply_button.pack(side='right')
        if self.target.current()<0:
            self.apply_button.configure(state='disabled')
            self.status.configure(text='Add commands for both blocks and a continuation first.' if pair else 'No later command is available.')

    def field(self,body,label):
        ttk.Label(body,text=label).pack(anchor='w')
        box=ttk.Combobox(body,state='readonly',width=68)
        box.pack(fill='x',pady=(2,8))
        return box

    def continuations(self,*_):
        first=self.start+self.target.current()+1
        self.after_row.configure(values=self.rows[first:])
        if first<len(self.rows):self.after_row.current(0)

    def apply(self):
        w=self.parent
        target=self.start+self.target.current()
        after=target+1+self.after_row.current() if self.pair else None
        try:
            w.remember_command()
            if self.redirect:w.structure.redirect(self.index,target)
            else:
                _,w.drafts=w.structure.insert_branch(self.index,self.op,target,w.drafts,after)
        except ValueError as error:
            self.status.configure(text=str(error))
            return
        self.close()
        w.render_commands(self.index)
        w.status.set('Branch changes staged. Check both paths before writing to ROM.')

    def close(self):
        self.destroy()
        self.parent.grab_set()

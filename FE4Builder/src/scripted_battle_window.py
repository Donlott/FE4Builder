"""Editor for the Prologue's single scripted exchange."""
import tkinter as tk
from tkinter import ttk, messagebox
from dialogue_picker import DialoguePicker
from scripted_battle import ScriptedBattle, Battle, preview
from ui_common import ask_unsaved, scrollable_frame


class BattleWindow(tk.Toplevel):
    def __init__(self,app,model,source=None):
        super().__init__(app)
        self.app,self.rom,self.source = app,model.rom,source
        self.title('FE4Builder - Scripted Battle Editor')
        self.geometry('950x715')
        self.minsize(760,540)
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.bind('<F5>',lambda _:self.launch())
        top=ttk.Frame(self,padding=12)
        top.pack(fill='x')
        ttk.Label(top,text='Scripted Battle Editor',style='Title.TLabel').pack(side='left')
        ttk.Button(top,text='Write to ROM',style='Primary.TButton',command=self.save).pack(side='right')
        ttk.Button(top,text='Save & Launch (F5)',command=self.launch).pack(side='right',padx=6)
        ttk.Button(top,text='Reload',command=self.reload).pack(side='right')
        self.location=ttk.Label(self,padding=(14,3),style='Footer.TLabel')
        self.location.pack(fill='x')
        self.status=tk.StringVar()
        ttk.Label(self,textvariable=self.status,padding=10,style='Footer.TLabel').pack(side='bottom',fill='x')
        body=scrollable_frame(self,padding=12)
        units=ttk.LabelFrame(body,text='Participants',padding=10)
        units.pack(fill='x')
        self.attacker=tk.StringVar()
        self.defender=tk.StringVar()
        self.slot=tk.StringVar()
        self.boxes=[]
        for i,(label,var) in enumerate([('Attacker',self.attacker),('Defender',self.defender),
                                        ('Defender inventory slot',self.slot)]):
            units.columnconfigure(i,weight=1 if i<2 else 0)
            ttk.Label(units,text=label).grid(row=0,column=i,sticky='w',padx=5)
            box=ttk.Combobox(units,textvariable=var,state='readonly',width=20)
            box.grid(row=1,column=i,sticky='ew',padx=5,pady=4)
            self.boxes.append(box)
        self.boxes[2].configure(values=list(range(1,8)))
        ttk.Label(units,text='Writing also updates the acting character and target in Set Scripted Action. Edit the tile in the Event Editor.',
                  style='Subtitle.TLabel',wraplength=670).grid(row=2,column=0,columnspan=3,sticky='w',padx=5)
        attack=ttk.LabelFrame(body,text='Exchange 1 of 1',padding=10)
        attack.pack(fill='x',pady=8)
        self.side=tk.StringVar()
        self.hit=tk.StringVar()
        self.crit=tk.BooleanVar()
        self.lethal=tk.BooleanVar()
        ttk.Label(attack,text='Strikes').grid(row=0,column=0,padx=5)
        ttk.Combobox(attack,state='readonly',textvariable=self.side,values=['Attacker','Defender'],width=13).grid(row=0,column=1)
        ttk.Combobox(attack,state='readonly',textvariable=self.hit,values=['Hit','Miss'],width=8).grid(row=0,column=2,padx=10)
        self.toggles=[]
        for i,(label,var) in enumerate([('Critical hit',self.crit),('Lethal damage',self.lethal)]):
            toggle=ttk.Checkbutton(attack,text=label,variable=var)
            toggle.grid(row=0,column=i+3,padx=6)
            self.toggles.append(toggle)
        self.outcome=ttk.Label(attack,style='Section.TLabel',wraplength=650)
        self.outcome.grid(row=1,column=0,columnspan=5,sticky='w',padx=5,pady=(8,0))
        self.pointers=[tk.IntVar(),tk.IntVar()]
        self.previews=[]
        dialogue=ttk.LabelFrame(body,text='Dialogue',padding=10)
        dialogue.pack(fill='x')
        dialogue.columnconfigure(1,weight=1)
        for i,title in enumerate(['Opening','Secondary']):
            ttk.Label(dialogue,text=title,width=12).grid(row=i,column=0,sticky='nw',pady=8)
            label=ttk.Label(dialogue,wraplength=420,justify='left')
            label.grid(row=i,column=1,sticky='w',pady=6)
            self.previews.append(label)
            ttk.Button(dialogue,text='Find dialogue...',command=lambda i=i:self.choose(i)).grid(row=i,column=2,padx=6)
            ttk.Button(dialogue,text='Clear',command=lambda i=i:self.pointers[i].set(0)).grid(row=i,column=3)
        ttk.Label(dialogue,text='Secondary text may appear if the target survives. Midir also has a separate chapter death quote.',
                  style='Subtitle.TLabel',wraplength=670).grid(row=2,column=0,columnspan=4,sticky='w',pady=(6,0))
        self.warning=ttk.Label(body,style='Warning.TLabel',wraplength=690,justify='left')
        self.warning.pack(fill='x',pady=8)
        self.loading=False
        for var in [self.attacker,self.defender,self.slot,self.side,self.hit,self.crit,self.lethal,*self.pointers]:
            var.trace_add('write',self.refresh)
        self.load(model)

    def load(self,model):
        self.loading=True
        self.model=model
        b=model.original
        self.location.configure(text=f'Prologue  /  Edain Abduction  /  Set Scripted Action $0B at ({model.x}, {model.y})     Battle $B182B7')
        self.labels={k:f'{v} (${k:04X})' for k,v in model.names.items()}
        for k in (b.attacker,b.defender):
            self.labels.setdefault(k,f'Unknown (${k:04X})')
        self.ids={v:k for k,v in self.labels.items()}
        for box in self.boxes[:2]:
            box.configure(values=list(self.ids))
        self.attacker.set(self.labels[b.attacker])
        self.defender.set(self.labels[b.defender])
        self.slot.set(str(b.slot))
        self.side.set('Attacker' if b.flags&1 else 'Defender')
        self.hit.set('Hit' if b.flags&8 else 'Miss')
        self.crit.set(bool(b.flags&4))
        self.lethal.set(bool(b.flags&2))
        self.pointers[0].set(b.opening)
        self.pointers[1].set(b.secondary)
        self.loading=False
        self.refresh()

    def draft(self):
        flags=int(self.side.get()=='Attacker') | self.lethal.get()<<1 | self.crit.get()<<2 | int(self.hit.get()=='Hit')<<3
        return Battle(self.ids[self.attacker.get()],self.ids[self.defender.get()],int(self.slot.get()),
                      self.pointers[0].get(),self.pointers[1].get(),flags)

    def pending(self):
        return self.model.original!=self.draft()

    def refresh(self,*_):
        if self.loading:return
        b=self.draft()
        actor,target=self.attacker.get(),self.defender.get()
        if not b.flags&1:actor,target=target,actor
        for toggle in self.toggles:
            toggle.configure(state='normal' if b.flags&8 else 'disabled')
        result='Miss (critical and lethal flags ignored)' if not b.flags&8 else (
            ('Critical hit' if self.crit.get() else 'Hit') + (' - target reduced to 0 HP' if b.fatal else ' - actual HP unchanged'))
        self.outcome.configure(text=f'{actor} vs. {target}    {result}')
        for label,ptr in zip(self.previews,(b.opening,b.secondary)):
            text=preview(self.rom,ptr)
            value='Unreadable dialogue' if text is None else ' '.join(text.split())
            label.configure(text=(f'${ptr:06X}  ' if ptr else '')+value[:95]+('...' if len(value)>95 else ''))
        self.warning.configure(text='\n'.join(self.model.warnings(b)))
        self.status.set('Unsaved battle changes' if self.pending() else 'Single exchange  /  Fixed size  /  Automatic backup on write')

    def choose(self,i):
        DialoguePicker(self,self.model.choices(),lambda row:self.pointers[i].set(row['pointer']))

    def save(self):
        if self.app.rom is not self.rom or not self.app.settle():return False
        b=self.draft()
        if not b.fatal and preview(self.rom,b.secondary) is None:
            if not messagebox.askyesno('Invalid secondary dialogue',
                    'This outcome can display garbled text. Clear the secondary dialogue before saving?',parent=self):
                return False
            self.pointers[1].set(0)
            b=self.draft()
        warnings=self.model.warnings(b)
        if warnings and not messagebox.askyesno('Review scripted battle','\n\n'.join(warnings)+'\n\nWrite these settings?',parent=self):
            return False
        before=bytes(self.rom.data)
        try:
            details=self.model.write(b)
            fresh=ScriptedBattle(self.rom)
            if details:self.rom.save_original('Scripted battle - Edain Abduction',details)
        except (ValueError,OSError,OverflowError) as error:
            self.rom.data[:]=before
            messagebox.showerror('Cannot write scripted battle',str(error),parent=self)
            return False
        self.load(fresh)
        self.app.refresh_after_history()
        if self.source and self.source.winfo_exists() and not self.source.pending() and self.source.current==fresh.event.index:
            self.source.load(self.source.current)
            self.source.commands.selection_set(str(fresh.index))
            self.source.commands.see(str(fresh.index))
        self.status.set('Battle saved with backup and undo history.' if details else 'No changes.')
        return True

    def launch(self):
        return self.app.save_and_launch(save_callback=self.save,parent=self)

    def reload(self):
        if self.pending() and not messagebox.askyesno('Reload battle','Discard unsaved battle changes?',parent=self):return
        try:self.load(ScriptedBattle(self.rom))
        except ValueError as error:messagebox.showerror('Cannot reload battle',str(error),parent=self)

    def close(self):
        if self.pending():
            answer=ask_unsaved(self,'Write the scripted battle changes to the opened ROM?')
            if answer is None or (answer and not self.save()):return
        self.destroy()

"""Create or retarget a custom chapter map event."""
import tkinter as tk
from tkinter import ttk,messagebox

from custom_events import MODES,CHAPTERS,FIRST,configure,describe,block_for,records,SLOTS
from event_commands import chapter_flag_options

# Highest documented native flag by chapter. Modified scripts may use more.
LAST_NATIVE=(30,53,57,46,63,64,48,63,64,54,53,78)


class TriggerWindow(tk.Toplevel):
    def __init__(self,parent,entry):
        block=block_for(parent.rom,True)
        self.slot=entry['custom'] if entry else None
        chapter=parent.chapter.current()
        if self.slot is None and block[15]>=SLOTS:
            raise ValueError('All 24 event slots are in use. Edit an existing custom event.')
        super().__init__(parent)
        self.transient(parent)
        self.title(('Edit trigger' if entry else 'New event')+' — '+CHAPTERS[chapter])
        self.chapter=chapter
        self.parent=parent
        body=ttk.Frame(self,padding=16)
        body.pack(fill='both',expand=True)
        body.columnconfigure(1,weight=1)
        settings=entry['settings'] if entry else {}
        self.name=ttk.Entry(body,width=40)
        self.name.insert(0,settings.get('name',''))
        self.mode=ttk.Combobox(body,state='readonly',values=MODES)
        self.mode.current(settings.get('mode',0))
        self.turn=ttk.Spinbox(body,from_=1,to=127)
        self.turn.set(settings['value'] if self.mode.current()==1 else 1)
        self.phase=ttk.Combobox(body,state='readonly',values=['Player']+[f'Faction slot {i}' for i in range(1,7)])
        self.phase.current(settings.get('phase',0))
        from event_flags import scan,suggested
        uses,skipped=scan(parent.rom)
        names=chapter_flag_options(chapter,parent.rom)
        labels=[f'{i} · {names[i]}' for i in range(80)]
        self.condition=ttk.Combobox(body,state='readonly',values=labels)
        self.condition.current(settings['value'] if self.mode.current()>1 else 0)
        self.done=ttk.Combobox(body,state='readonly',values=labels)
        self.known={i for i in names if i<=LAST_NATIVE[chapter] or (uses.get((chapter,i)) and i!=settings.get('flag'))}
        default=-1 if skipped else suggested(parent.rom,chapter,uses) or -1
        flag=settings.get('flag',default)
        if flag>=0:self.done.current(flag)
        for row,(label,widget) in enumerate(zip(
                ('Event name','Trigger','Turn','Phase','Condition flag','Completion flag'),
                (self.name,self.mode,self.turn,self.phase,self.condition,self.done))):
            ttk.Label(body,text=label).grid(row=row,column=0,sticky='w',padx=(0,12))
            widget.grid(row=row,column=1,sticky='ew',pady=3)
        self.enabled=tk.BooleanVar(value=bool(settings.get('enabled',True)))
        ttk.Checkbutton(body,text='Enable when the script has commands',variable=self.enabled).grid(row=6,column=1,sticky='w',pady=6)
        self.help=ttk.Label(body,wraplength=440,justify='left')
        self.help.grid(row=7,columnspan=2,sticky='w',pady=5)
        note=('The game sets the completion flag when the event starts. It can run again if the flag is cleared. '
              'Choose an unused flag. Modified scripts may already use unnamed flags.')
        if not entry:
            note+='\n\nCreating writes an empty script to the ROM with a backup. The first event reserves bank $4E and installs two engine hooks. Insert commands and write again to activate it.'
        ttk.Label(body,text=note,wraplength=440,justify='left').grid(row=8,columnspan=2,sticky='w',pady=6)
        actions=ttk.Frame(body)
        actions.grid(row=9,columnspan=2,sticky='e',pady=(8,0))
        ttk.Button(actions,text='Cancel',command=self.close).pack(side='left',padx=6)
        ttk.Button(actions,text='Write trigger to ROM' if entry else 'Create event in ROM',style='Primary.TButton',command=self.save).pack(side='left')
        self.mode.bind('<<ComboboxSelected>>',self.update_fields)
        self.update_fields()
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.bind('<Escape>',lambda _:self.close())
        self.grab_set()
        self.name.focus_set()

    def update_fields(self,*_):
        mode=self.mode.current()
        self.turn.configure(state='normal' if mode==1 else 'disabled')
        self.phase.configure(state='readonly' if mode==1 else 'disabled')
        self.condition.configure(state='readonly' if mode>=2 else 'disabled')
        self.help.configure(text=(
            'Runs on the first available map check, including when loading a chapter in progress. This does not replace the opening scene.',
            'Runs on the selected phase check. A built-in scene or another event can take that check and prevent this event from running. Use an unoccupied phase.',
            'Runs at an available map check while the condition flag is ON. It may already be on when you load a save.',
            'Runs at an available map check while the condition flag is OFF. This can happen immediately.')[mode])

    def close(self):
        self.destroy()
        self.parent.grab_set()

    def save(self):
        parent=self.parent
        rom=parent.rom
        flag=self.done.current()
        if flag in self.known and not messagebox.askyesno('Possible flag conflict',
                'This flag is in the native range or has an indexed use. Sharing it can skip a scene or block progression. Use it anyway?',parent=self):return
        before=bytes(rom.data)
        try:
            if parent.app.rom is not rom:raise ValueError('Reopen the editor for the current ROM.')
            mode=self.mode.current()
            value=int(self.turn.get()) if mode==1 else self.condition.current() if mode>=2 else 0
            slot=configure(rom,self.slot,self.chapter,mode,value,self.phase.current(),flag,self.enabled.get(),self.name.get())
            if before!=rom.data:
                record=list(records(block_for(rom)))[slot]
                rom.save_original('Custom event: '+record['name'],[CHAPTERS[self.chapter],describe(record)])
        except (ValueError,OSError,OverflowError) as error:
            rom.data[:]=before
            messagebox.showerror('Cannot save trigger',str(error),parent=self)
            return
        self.close()
        parent.app.refresh_after_history()
        parent.refresh_entries()
        parent.focus_event(FIRST+slot)
        parent.tabs.select(0)

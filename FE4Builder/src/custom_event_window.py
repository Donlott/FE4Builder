"""Create or retarget a custom chapter map event."""
import tkinter as tk
from tkinter import ttk,messagebox

from custom_events import MODES,CHAPTERS,FIRST,configure,describe,block_for,records,SLOTS,AREA,DEFEAT,VISIT,SEIZE,CASTLE,ANY,locations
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
        self.condition.current(settings['value'] if self.mode.current() in (2,3) else 0)
        self.done=ttk.Combobox(body,state='readonly',values=labels)
        self.known={i for i in names if i<=LAST_NATIVE[chapter] or (uses.get((chapter,i)) and i!=settings.get('flag'))}
        default=-1 if skipped else suggested(parent.rom,chapter,uses) or -1
        flag=settings.get('flag',default)
        if flag>=0:self.done.current(flag)
        self.pending_flag=ttk.Combobox(body,state='readonly',values=labels)
        from event_flags import labels as custom_labels
        reserved=custom_labels(parent.rom)
        spare=next((i for i in reversed(range(80)) if i!=flag and i not in self.known
                    and f'{chapter}:{i}' not in reserved and not skipped),None)
        pending=settings.get('pending',spare)
        if pending is not None:self.pending_flag.current(pending)
        self.unit=ttk.Combobox(body,state='readonly')
        self.faction=ttk.Combobox(body,state='readonly')
        self.location=ttk.Combobox(body,state='readonly')
        self.settings=settings
        self.unit_ids=[]
        self.location_ids=[]
        self.faction_ids=[]
        self.characters=None
        self.previous=None
        self.coords=ttk.Frame(body)
        self.rect=[]
        for j,v in enumerate(settings.get('rect',(0,0,0,0))):
            ttk.Label(self.coords,text=('X','Y',' to X','Y')[j]).pack(side='left')
            box=ttk.Spinbox(self.coords,from_=0,to=63,width=3)
            box.set(v)
            box.pack(side='left')
            self.rect.append(box)
        ttk.Button(self.coords,text='Map...',width=7,command=self.pick).pack(side='right')
        self.fields=[]
        for row,(label,widget,modes) in enumerate([
                ('Event name',self.name,None),('Trigger',self.mode,None),
                ('Turn',self.turn,[1]),('Phase',self.phase,[1]),('Condition flag',self.condition,[2,3]),
                ('Character',self.unit,[AREA,DEFEAT,VISIT,CASTLE]),('Faction',self.faction,[AREA,SEIZE]),
                ('Area corners',self.coords,[AREA]),('Location',self.location,[VISIT,SEIZE,CASTLE]),
                ('Pending flag',self.pending_flag,range(AREA,len(MODES))),('Completion flag',self.done,None)]):
            caption=ttk.Label(body,text=label)
            caption.grid(row=row,column=0,sticky='w',padx=(0,12))
            widget.grid(row=row,column=1,sticky='ew',pady=3)
            self.fields.append((caption,widget,modes))
        self.enabled=tk.BooleanVar(value=bool(settings.get('enabled',True)))
        ttk.Checkbutton(body,text='Enable when the script has commands',variable=self.enabled).grid(row=11,column=1,sticky='w',pady=6)
        self.help=ttk.Label(body,wraplength=440,justify='left')
        self.help.grid(row=12,columnspan=2,sticky='w',pady=5)
        note=('The game sets the completion flag when the event starts. It can run again if the flag is cleared. '
              'Choose an unused flag. Modified scripts may already use unnamed flags.')
        if not entry:
            note+='\n\nCreating writes an empty script to the ROM with a backup. The first event reserves bank $4E and installs two engine hooks. Insert commands and write again to activate it.'
        ttk.Label(body,text=note,wraplength=440,justify='left').grid(row=13,columnspan=2,sticky='w',pady=6)
        actions=ttk.Frame(body)
        actions.grid(row=14,columnspan=2,sticky='e',pady=(8,0))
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
        for caption,widget,modes in self.fields:
            for item in (caption,widget):
                if modes is None or mode in modes:item.grid()
                else:item.grid_remove()
        if mode==self.previous:return
        def choices(widget,old,items,default):
            key=old[widget.current()] if old and widget.current()>=0 else default
            ids=list(items)
            widget.configure(values=[f'{items[i]} [{i}]' if i!=ANY else items[i] for i in ids])
            widget.set('')
            if key in ids:widget.current(ids.index(key))
            elif len(ids)==1:widget.current(0)
            return ids
        if mode in (AREA,DEFEAT,VISIT,CASTLE):
            if self.characters is None:
                from event_commands import undeploy_options
                self.characters=undeploy_options(self.parent.rom)
            units={} if mode==DEFEAT else {ANY:'Any character'}
            units.update({i:self.characters.get(i,'Unnamed') for i in range(1,697)})
            self.unit_ids=choices(self.unit,self.unit_ids,units,self.settings.get('unit',ANY))
        if mode in (AREA,SEIZE):
            factions={0:'Player',**{i:f'Faction slot {i}' for i in range(1,7)}}
            if mode==AREA:factions[255]='Any faction'
            self.faction_ids=choices(self.faction,self.faction_ids,factions,self.settings.get('faction',0))
        if mode in (VISIT,SEIZE,CASTLE):
            try:sites=locations(self.parent.rom,self.chapter,mode)
            except ValueError:sites={}
            self.location.set('')
            default=self.settings.get('location') if self.settings.get('mode')==mode else None
            self.location_ids=choices(self.location,[],sites,default)
        self.previous=mode
        self.help.configure(text=(
            'Runs on the first available map check, including when loading a chapter in progress. This does not replace the opening scene.',
            'Runs on the selected phase check. A built-in scene or another event can take that check and prevent this event from running. Use an unoccupied phase.',
            'Runs at an available map check while the condition flag is ON. It may already be on when you load a save.',
            'Runs at an available map check while the condition flag is OFF. This can happen immediately.',
            'Checks the unit position reported by the game. Both corners count. Use the same tile twice for a single tile. Passing through may not count.',
            'Runs when the selected character dies and their map sprite disappears. Any faction can defeat them. Shared character IDs may match several units.',
            'Uses the village Visit action. The original reward runs first. The location follows the village if you move it.',
            'Checks which faction takes the castle. If the original seizure ends the chapter, the follow-up may never run.',
            'Runs when the selected character enters this castle’s services menu. Simply standing on the castle does not count.')[mode])
        if mode>=AREA:
            self.help.configure(text=self.help.cget('text')+'\n\nThe pending flag remembers the action until a map check is free. Reserve both flags. The acting unit is not retained in a unit slot.')

    def pick(self):
        try:return AreaPicker(self)
        except (ValueError,IndexError) as error:messagebox.showerror('Map unavailable',str(error),parent=self)

    def parameters(self,mode):
        def selected(widget,ids,label):
            if widget.current()<0:raise ValueError('Choose '+label+'.')
            return ids[widget.current()]
        if mode<AREA:return {}
        data=dict(pending=self.pending_flag.current())
        if mode!=SEIZE:data['unit']=selected(self.unit,self.unit_ids,'a character')
        if mode in (AREA,SEIZE):data['faction']=selected(self.faction,self.faction_ids,'a faction')
        if mode in (VISIT,SEIZE,CASTLE):data['location']=selected(self.location,self.location_ids,'a location')
        if mode==AREA:data['rect']=tuple(int(box.get()) for box in self.rect)
        return data

    def close(self):
        self.destroy()
        self.parent.grab_set()

    def save(self):
        parent=self.parent
        rom=parent.rom
        flag=self.done.current()
        pending=self.pending_flag.current()
        conflict=(self.mode.current()>=AREA and pending in self.known
                  and pending!=self.settings.get('pending'))
        if (flag in self.known or conflict) and not messagebox.askyesno('Possible flag conflict',
                'This flag is in the native range or has an indexed use. Sharing it can skip a scene or block progression. Use it anyway?',parent=self):return
        before=bytes(rom.data)
        try:
            if self.slot is not None:
                current=list(records(block_for(rom,True)))
                if self.slot>=len(current) or current[self.slot]!=self.settings:
                    raise ValueError('This trigger changed. Reopen the editor before saving.')
            if parent.app.rom is not rom:raise ValueError('Reopen the editor for the current ROM.')
            mode=self.mode.current()
            value=int(self.turn.get()) if mode==1 else self.condition.current() if mode in (2,3) else 0
            slot=configure(rom,self.slot,self.chapter,mode,value,self.phase.current(),flag,self.enabled.get(),self.name.get(),**self.parameters(mode))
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


class AreaPicker(tk.Toplevel):
    def __init__(self,owner):
        import base64
        from chapter_maps import ChapterMap
        from portraits import png_bytes
        model=ChapterMap(owner.parent.rom,owner.chapter)
        x,y,right,bottom=model.bounds
        pixels=[row[x*16:right*16] for row in model.pixels()[y*16:bottom*16]]
        data=base64.b64encode(png_bytes(pixels,model.palette)).decode('ascii')
        super().__init__(owner)
        self.title('Select area — '+CHAPTERS[owner.chapter])
        self.transient(owner)
        self.grab_set()
        self.owner=owner
        self.bounds=model.bounds
        self.first=None
        self.status=ttk.Label(self,text='Click two opposite corners. Click the same tile twice for a single tile.',padding=8)
        self.status.pack(fill='x')
        ttk.Button(self,text='Cancel',command=self.close).pack(side='bottom',pady=6)
        frame=ttk.Frame(self)
        frame.pack(fill='both',expand=True)
        w,h=(right-x)*16,(bottom-y)*16
        canvas=self.canvas=tk.Canvas(frame,width=min(w,900),height=min(h,self.winfo_screenheight()-210),
                                    scrollregion=(0,0,w,h),highlightthickness=0,background='#172432')
        xs=ttk.Scrollbar(frame,orient='horizontal',command=canvas.xview)
        ys=ttk.Scrollbar(frame,command=canvas.yview)
        xs.pack(side='bottom',fill='x')
        ys.pack(side='right',fill='y')
        canvas.configure(xscrollcommand=xs.set,yscrollcommand=ys.set)
        canvas.pack(fill='both',expand=True)
        self.image=tk.PhotoImage(master=self,data=data)
        canvas.create_image(0,0,anchor='nw',image=self.image)
        canvas.bind('<MouseWheel>',lambda e:canvas.yview_scroll(-3 if e.delta>0 else 3,'units'))
        canvas.bind('<Button-4>',lambda e:canvas.yview_scroll(-3,'units'))
        canvas.bind('<Button-5>',lambda e:canvas.yview_scroll(3,'units'))
        canvas.bind('<Motion>',self.preview)
        canvas.bind('<Button-1>',self.choose)
        self.protocol('WM_DELETE_WINDOW',self.close)
        self.bind('<Escape>',lambda _:self.close())

    def preview(self,event):
        left,top,right,bottom=self.bounds
        c=self.canvas
        x,y=int(c.canvasx(event.x)//16)+left,int(c.canvasy(event.y)//16)+top
        if not (left<=x<right and top<=y<bottom):return
        a,b=self.first or (x,y)
        x1,x2=sorted((a,x))
        y1,y2=sorted((b,y))
        c.delete('selection')
        c.create_rectangle((x1-left)*16,(y1-top)*16,(x2-left+1)*16,(y2-top+1)*16,
                           tags='selection',outline='#ffe261',width=3)
        hint='Click the opposite corner' if self.first else 'Click the first corner'
        self.status.configure(text=f'{hint}   ·   ({x1}, {y1}) to ({x2}, {y2})   ·   {x2-x1+1} × {y2-y1+1} tiles')
        return x1,y1,x2,y2

    def choose(self,event):
        bounds=self.preview(event)
        if not bounds:return
        if self.first is None:
            self.first=bounds[:2]
            self.preview(event)
            return
        for box,value in zip(self.owner.rect,bounds):box.set(value)
        self.close()

    def close(self):
        self.destroy()
        self.owner.grab_set()
